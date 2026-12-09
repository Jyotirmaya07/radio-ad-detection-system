import os
import joblib
import numpy as np
import librosa
import random
from typing import Dict, List, Tuple
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
from app.services import feature_service

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AUDIO_DATASET_DIR = os.path.join(BASE_DIR, "dataset", "audio")
MODELS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
MODEL_PATH = os.path.join(MODELS_DIR, "radio_ad_classifier.pkl")
SCALER_PATH = os.path.join(MODELS_DIR, "scaler.pkl")
METRICS_PATH = os.path.join(MODELS_DIR, "evaluation_metrics.json")

CLASSES = ["music_song", "advertisement", "promotional_jingle"]

CLASS_DISPLAY_NAMES = {
    "music_song": "Music",
    "advertisement": "Advertisement",
    "promotional_jingle": "Jingle"
}

FEATURE_KEYS = [
    "rms_mean", "rms_std",
    "zcr_mean", "zcr_std",
    "spectral_centroid_mean", "spectral_centroid_std",
    "spectral_rolloff_mean",
    "mfcc_1_mean", "mfcc_2_mean", "mfcc_3_mean", "mfcc_4_mean", "mfcc_5_mean",
    "mfcc_6_mean", "mfcc_7_mean", "mfcc_8_mean", "mfcc_9_mean", "mfcc_10_mean",
    "mfcc_11_mean", "mfcc_12_mean", "mfcc_13_mean",
    "mfcc_1_std", "mfcc_2_std"
]

def extract_features_from_real_audio_dataset(
    window_duration: float = 2.0,
    step_size: float = 1.0
) -> Tuple[List[Dict], List[str]]:
    """
    Scans backend/dataset/audio/{music, advertisement, jingle}/
    Extracts 22-dimensional feature vector for every sliding window.
    Returns (records, unique_source_files)
    """
    records = []
    unique_sources = []

    for cls_folder in ["music", "advertisement", "jingle"]:
        cls_key = "music_song" if cls_folder == "music" else "advertisement" if cls_folder == "advertisement" else "promotional_jingle"
        folder_path = os.path.join(AUDIO_DATASET_DIR, cls_folder)
        
        if not os.path.exists(folder_path):
            continue

        for fname in sorted(os.listdir(folder_path)):
            if not fname.endswith((".wav", ".mp3", ".m4a", ".ogg")):
                continue

            file_path = os.path.join(folder_path, fname)
            unique_sources.append((fname, cls_key))

            try:
                y, sr = librosa.load(file_path, sr=16000, mono=True)
                duration = len(y) / sr
                curr_t = 0.0

                while curr_t < duration:
                    end_t = min(curr_t + window_duration, duration)
                    start_s = int(curr_t * sr)
                    end_s = int(end_t * sr)
                    chunk = y[start_s:end_s]

                    if len(chunk) < int(1.0 * sr) and len(records) > 0:
                        break

                    feats = feature_service.extract_audio_features(chunk, sr=sr)
                    vec = [float(feats.get(k, 0.0)) for k in FEATURE_KEYS]

                    records.append({
                        "source_file": fname,
                        "start_time": round(curr_t, 2),
                        "end_time": round(end_t, 2),
                        "class_label": cls_key,
                        "display_label": CLASS_DISPLAY_NAMES[cls_key],
                        "feature_vector": vec,
                        "features_dict": feats
                    })

                    curr_t += step_size
            except Exception as e:
                print(f"Error processing dataset file {fname}: {e}")

    return records, unique_sources

def train_and_evaluate_model_no_leakage() -> Dict:
    """
    Builds training dataset from REAL audio recordings.
    Splits at SOURCE AUDIO FILE level to prevent train/test leakage.
    Evaluates on HELD-OUT TEST SET and saves metrics & model checkpoint.
    """
    os.makedirs(MODELS_DIR, exist_ok=True)

    records, unique_sources = extract_features_from_real_audio_dataset()
    if not records:
        raise ValueError("No real audio dataset files found in backend/dataset/audio/")

    # 1. Group source files by class to perform balanced source-level split
    files_by_class = {"music_song": [], "advertisement": [], "promotional_jingle": []}
    for fname, cls_key in unique_sources:
        files_by_class[cls_key].append(fname)

    train_files = set()
    val_files = set()
    test_files = set()

    # Source-level split (~70% train, 15% val, 15% test)
    for cls_key, flist in files_by_class.items():
         # Randomized but reproducible source-level split.
         # This prevents filename ordering from deciding
         # which recordings become train/test data.
         flist = list(flist)
         rng = random.Random(42)
         rng.shuffle(flist)
         n = len(flist)
         n_train = max(
          1,
          int(0.70 * n)
         )

         n_val = (
          max(
            1,
            int(0.15 * n)
          )
           if n >= 3
           else 0
         )

         train_files.update(
         flist[:n_train]
         )

         if (
          n_val > 0
          and n_train + n_val <= n
         ):

           val_files.update(
            flist[
                n_train:
                n_train + n_val
            ]
           )

           test_files.update(
            flist[
                n_train + n_val:
            ]
           )

         else:

           test_files.update(
             flist[n_train:]
          )
         if n_val > 0 and n_train + n_val <= n:
            val_files.update(flist[n_train:n_train + n_val])
            test_files.update(flist[n_train + n_val:])
         else:
            # Fallback for smaller file sets
            test_files.update(flist[n_train:])

    # Ensure at least 1 test file if small set
    if not test_files and len(train_files) > 1:
        pop_f = list(train_files)[-1]
        train_files.remove(pop_f)
        test_files.add(pop_f)

    # 2. Partition dataset window records using source_file key
    X_train, y_train = [], []
    X_test, y_test = [], []
    X_val, y_val = [], []

    for r in records:
        src = r["source_file"]
        vec = r["feature_vector"]
        lbl = r["display_label"]

        if src in train_files:
            X_train.append(vec)
            y_train.append(lbl)
        elif src in test_files:
            X_test.append(vec)
            y_test.append(lbl)
        else:
            X_val.append(vec)
            y_val.append(lbl)

    X_train, y_train = np.array(X_train, dtype=np.float32), np.array(y_train)
    X_test, y_test = np.array(X_test, dtype=np.float32), np.array(y_test)

    # Scale features
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test) if len(X_test) > 0 else X_train_scaled

    # Train RandomForest model
    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=16,
        min_samples_leaf=2,
        max_features="sqrt",

        class_weight={
            "Music": 1.0,
            "Advertisement": 1.6,
            "Jingle": 1.15,
        },
         random_state=42,
         n_jobs=-1
    )
    model.fit(X_train_scaled, y_train)

    # Save trained checkpoint files
    joblib.dump(model, MODEL_PATH)
    joblib.dump(scaler, SCALER_PATH)

    # 3. Evaluate on HELD-OUT TEST SET
    y_pred = model.predict(X_test_scaled)
    acc = float(accuracy_score(y_test, y_pred))
    
    target_names = ["Music", "Advertisement", "Jingle"]
    report = classification_report(y_test, y_pred, target_names=target_names, output_dict=True, zero_division=0)
    cm = confusion_matrix(y_test, y_pred, labels=target_names).tolist()

    # Calculate test sample count per class
    unique_test, counts_test = np.unique(y_test, return_counts=True)
    test_counts_dict = {str(k): int(v) for k, v in zip(unique_test, counts_test)}

    eval_results = {
        "dataset_summary": {
            "total_audio_files": len(unique_sources),
            "train_source_files": list(train_files),
            "test_source_files": list(test_files),
            "total_windows": len(records),
            "train_windows_count": len(X_train),
            "test_windows_count": len(X_test)
        },
        "held_out_test_metrics": {
            "overall_accuracy": round(acc * 100.0, 2),
            "test_sample_counts": test_counts_dict,
            "confusion_matrix": {
                "labels": target_names,
                "matrix": cm
            },
            "per_class": {
                "Music": {
                    "precision": round(report.get("Music", {}).get("precision", 0) * 100, 1),
                    "recall": round(report.get("Music", {}).get("recall", 0) * 100, 1),
                    "f1_score": round(report.get("Music", {}).get("f1-score", 0) * 100, 1)
                },
                "Advertisement": {
                    "precision": round(report.get("Advertisement", {}).get("precision", 0) * 100, 1),
                    "recall": round(report.get("Advertisement", {}).get("recall", 0) * 100, 1),
                    "f1_score": round(report.get("Advertisement", {}).get("f1-score", 0) * 100, 1)
                },
                "Jingle": {
                    "precision": round(report.get("Jingle", {}).get("precision", 0) * 100, 1),
                    "recall": round(report.get("Jingle", {}).get("recall", 0) * 100, 1),
                    "f1_score": round(report.get("Jingle", {}).get("f1-score", 0) * 100, 1)
                }
            }
        }
    }

    return eval_results
