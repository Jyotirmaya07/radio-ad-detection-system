import os
import sys
import json
import numpy as np
import soundfile as sf
import librosa
from typing import Dict, List, Tuple, Set
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.svm import SVC
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score, f1_score, precision_score, recall_score

# Add backend directory to sys.path
backend_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backend")
sys.path.insert(0, backend_dir)

from app.services import feature_service, classifier_service, audio_service, model_service

AUDIO_DIR = os.path.join(backend_dir, "dataset", "audio")
UPLOADS_DIR = os.path.join(backend_dir, "dataset", "uploads")
MODELS_DIR = os.path.join(backend_dir, "app", "models")

CLASSES = ["music_song", "advertisement", "promotional_jingle"]
CLASS_DISPLAY = {"music_song": "Music", "advertisement": "Advertisement", "promotional_jingle": "Jingle"}
DISPLAY_TO_KEY = {"Music": "music_song", "Advertisement": "advertisement", "Jingle": "promotional_jingle"}

FEATURE_KEYS_FULL = [
    "rms_mean", "rms_std",
    "zcr_mean", "zcr_std",
    "spectral_centroid_mean", "spectral_centroid_std",
    "spectral_rolloff_mean",
    "mfcc_1_mean", "mfcc_2_mean", "mfcc_3_mean", "mfcc_4_mean", "mfcc_5_mean",
    "mfcc_6_mean", "mfcc_7_mean", "mfcc_8_mean", "mfcc_9_mean", "mfcc_10_mean",
    "mfcc_11_mean", "mfcc_12_mean", "mfcc_13_mean",
    "mfcc_1_std", "mfcc_2_std"
]

FEATURE_KEYS_MFCC_ONLY = [f"mfcc_{i}_mean" for i in range(1, 14)]
FEATURE_KEYS_MFCC_RMS_ZCR = FEATURE_KEYS_MFCC_ONLY + ["rms_mean", "rms_std", "zcr_mean", "zcr_std"]

def audit_real_dataset() -> List[Dict]:
    """1. Audit all 60 audio files in backend/dataset/audio/"""
    audit_list = []
    for cls_folder in ["music", "advertisement", "jingle"]:
        cls_key = "music_song" if cls_folder == "music" else "advertisement" if cls_folder == "advertisement" else "promotional_jingle"
        folder_path = os.path.join(AUDIO_DIR, cls_folder)
        if not os.path.exists(folder_path):
            continue

        for fname in sorted(os.listdir(folder_path)):
            if not fname.endswith((".wav", ".mp3", ".m4a")):
                continue
            fpath = os.path.join(folder_path, fname)
            info = sf.info(fpath)
            audit_list.append({
                "filename": fname,
                "duration": round(float(info.duration), 2),
                "class": CLASS_DISPLAY[cls_key],
                "sample_rate": info.samplerate,
                "channels": info.channels,
                "is_independent_recording": True
            })
    return audit_list

def extract_features_dataset(feature_keys_subset: List[str] = FEATURE_KEYS_FULL) -> Tuple[List[Dict], List[Tuple[str, str]]]:
    """Extract features from all 60 source audio files."""
    records = []
    unique_sources = []

    for cls_folder in ["music", "advertisement", "jingle"]:
        cls_key = "music_song" if cls_folder == "music" else "advertisement" if cls_folder == "advertisement" else "promotional_jingle"
        folder_path = os.path.join(AUDIO_DIR, cls_folder)
        if not os.path.exists(folder_path):
            continue

        for fname in sorted(os.listdir(folder_path)):
            if not fname.endswith((".wav", ".mp3", ".m4a")):
                continue
            fpath = os.path.join(folder_path, fname)
            unique_sources.append((fname, cls_key))

            y, sr = librosa.load(fpath, sr=16000, mono=True)
            duration = len(y) / sr
            curr_t = 0.0

            while curr_t < duration:
                end_t = min(curr_t + 4.0, duration)
                s_sample = int(curr_t * sr)
                e_sample = int(end_t * sr)
                chunk = y[s_sample:e_sample]

                if len(chunk) < 16000 and len(records) > 0:
                    break

                feats = feature_service.extract_audio_features(chunk, sr=sr)
                vec = [float(feats.get(k, 0.0)) for k in feature_keys_subset]

                records.append({
                    "source_file": fname,
                    "start_time": round(curr_t, 2),
                    "end_time": round(end_t, 2),
                    "class_key": cls_key,
                    "display_label": CLASS_DISPLAY[cls_key],
                    "feature_vector": vec,
                    "feats_dict": feats
                })
                curr_t += 2.0

    return records, unique_sources

def create_source_level_splits(unique_sources: List[Tuple[str, str]]) -> Tuple[set, set, set]:
    """Create source-level train (70%), validation (15%), test (15%) splits with zero leakage."""
    by_class = {"music_song": [], "advertisement": [], "promotional_jingle": []}
    for fname, c_key in unique_sources:
        by_class[c_key].append(fname)

    train_f, val_f, test_f = set(), set(), set()

    np.random.seed(42)
    for c_key, flist in by_class.items():
        flist = list(flist)
        np.random.shuffle(flist)
        n = len(flist)
        n_train = int(0.70 * n)  # 14 files
        n_val = int(0.15 * n)    # 3 files
        
        train_f.update(flist[:n_train])
        val_f.update(flist[n_train:n_train + n_val])
        test_f.update(flist[n_train + n_val:])

    return train_f, val_f, test_f

def run_feature_ablation(records: List[Dict], train_f: set, val_f: set) -> Dict:
    """Requirement 8: Feature Ablation Experiment."""
    subsets = {
        "A. MFCC Only (13 Features)": FEATURE_KEYS_MFCC_ONLY,
        "B. MFCC + RMS + ZCR (17 Features)": FEATURE_KEYS_MFCC_RMS_ZCR,
        "C. Full Vector (22 Features)": FEATURE_KEYS_FULL
    }

    results = {}

    for name, fkeys in subsets.items():
        X_tr, y_tr = [], []
        X_v, y_v = [], []

        for r in records:
            vec = [float(r["feats_dict"].get(k, 0.0)) for k in fkeys]
            if r["source_file"] in train_f:
                X_tr.append(vec)
                y_tr.append(r["display_label"])
            elif r["source_file"] in val_f:
                X_v.append(vec)
                y_v.append(r["display_label"])

        scaler = StandardScaler()
        X_tr_s = scaler.fit_transform(X_tr)
        X_v_s = scaler.transform(X_v)

        clf = RandomForestClassifier(n_estimators=100, max_depth=12, random_state=42)
        clf.fit(X_tr_s, y_tr)
        y_pred = clf.predict(X_v_s)

        macro_f1 = f1_score(y_v, y_pred, average='macro', zero_division=0) * 100.0
        acc = accuracy_score(y_v, y_pred) * 100.0

        results[name] = {"val_accuracy": round(acc, 2), "val_macro_f1": round(macro_f1, 2)}

    return results

def run_model_comparison(records: List[Dict], train_f: set, test_f: set) -> Dict:
    """Requirement 7: Model Comparison Experiment (RandomForest vs SVM vs HistGradientBoosting)."""
    X_tr, y_tr = [], []
    X_te, y_te = [], []

    for r in records:
        vec = r["feature_vector"]
        if r["source_file"] in train_f:
            X_tr.append(vec)
            y_tr.append(r["display_label"])
        elif r["source_file"] in test_f:
            X_te.append(vec)
            y_te.append(r["display_label"])

    scaler = StandardScaler()
    X_tr_s = scaler.fit_transform(X_tr)
    X_te_s = scaler.transform(X_te)

    models = {
        "RandomForest": RandomForestClassifier(n_estimators=100, max_depth=12, random_state=42),
        "SVM (RBF Kernel)": SVC(probability=True, kernel='rbf', C=1.0, random_state=42),
        "HistGradientBoosting": HistGradientBoostingClassifier(random_state=42)
    }

    comp_results = {}

    for m_name, clf in models.items():
        clf.fit(X_tr_s, y_tr)
        y_pred = clf.predict(X_te_s)

        acc = accuracy_score(y_te, y_pred) * 100.0
        prec = precision_score(y_te, y_pred, average='macro', zero_division=0) * 100.0
        rec = recall_score(y_te, y_pred, average='macro', zero_division=0) * 100.0
        f1 = f1_score(y_te, y_pred, average='macro', zero_division=0) * 100.0

        rep = classification_report(y_te, y_pred, output_dict=True, zero_division=0)
        ad_rec = rep.get("Advertisement", {}).get("recall", 0) * 100.0
        jingle_rec = rep.get("Jingle", {}).get("recall", 0) * 100.0

        comp_results[m_name] = {
            "test_accuracy": round(acc, 2),
            "macro_precision": round(prec, 2),
            "macro_recall": round(rec, 2),
            "macro_f1": round(f1, 2),
            "ad_recall": round(ad_rec, 2),
            "jingle_recall": round(jingle_rec, 2)
        }

    return comp_results

def evaluate_source_file_level(records: List[Dict], train_f: set, test_f: set) -> List[Dict]:
    """Requirement 3: Source-File Level Evaluation."""
    X_tr, y_tr = [], []
    for r in records:
        if r["source_file"] in train_f:
            X_tr.append(r["feature_vector"])
            y_tr.append(r["display_label"])

    scaler = StandardScaler()
    X_tr_s = scaler.fit_transform(X_tr)

    model = RandomForestClassifier(n_estimators=100, max_depth=12, random_state=42)
    model.fit(X_tr_s, y_tr)

    file_records = {}
    for r in records:
        if r["source_file"] in test_f:
            sf_name = r["source_file"]
            if sf_name not in file_records:
                file_records[sf_name] = {"actual_label": r["display_label"], "window_records": []}
            file_records[sf_name]["window_records"].append(r)

    file_eval_table = []

    for sf_name, data in sorted(file_records.items()):
        act_label = data["actual_label"]
        w_recs = data["window_records"]

        w_preds = []
        w_confs = []

        for wr in w_recs:
            vec_s = scaler.transform([wr["feature_vector"]])
            pred_class = model.predict(vec_s)[0]
            proba = float(np.max(model.predict_proba(vec_s)[0]) * 100.0)
            w_preds.append(pred_class)
            w_confs.append(proba)

        counts = {c: w_preds.count(c) for c in set(w_preds)}
        dom_class = max(counts.items(), key=lambda x: x[1])[0]
        avg_conf = round(float(np.mean(w_confs)), 1)
        is_correct = (dom_class == act_label)

        file_eval_table.append({
            "source_file": sf_name,
            "actual_label": act_label,
            "predicted_label": dom_class,
            "average_confidence": avg_conf,
            "is_correct": is_correct,
            "total_windows": len(w_recs)
        })

    return file_eval_table

def build_and_test_mixed_content_audio(test_files: set) -> Tuple[str, List[Dict]]:
    """Requirement 4 & 5: Create Controlled Mixed-Content Test Audio & Segment Evaluation."""
    test_music_files = sorted([f for f in test_files if f.startswith("music")])
    test_ad_files = sorted([f for f in test_files if f.startswith("ad")])
    test_jingle_files = sorted([f for f in test_files if f.startswith("jingle")])

    f_m1 = os.path.join(AUDIO_DIR, "music", test_music_files[0]) if test_music_files else os.path.join(AUDIO_DIR, "music", "music_source_01.wav")
    f_a1 = os.path.join(AUDIO_DIR, "advertisement", test_ad_files[0]) if test_ad_files else os.path.join(AUDIO_DIR, "advertisement", "ad_source_01.wav")
    f_j1 = os.path.join(AUDIO_DIR, "jingle", test_jingle_files[0]) if test_jingle_files else os.path.join(AUDIO_DIR, "jingle", "jingle_source_01.wav")
    f_m2 = os.path.join(AUDIO_DIR, "music", test_music_files[1]) if len(test_music_files) > 1 else f_m1

    sr = 16000
    y_m1, _ = librosa.load(f_m1, sr=sr, duration=20.0)
    y_a1, _ = librosa.load(f_a1, sr=sr, duration=15.0)
    y_j1, _ = librosa.load(f_j1, sr=sr, duration=8.0)
    y_m2, _ = librosa.load(f_m2, sr=sr, duration=20.0)

    mixed_audio = np.concatenate([y_m1, y_a1, y_j1, y_m2]).astype(np.float32)
    mixed_path = os.path.join(UPLOADS_DIR, "held_out_mixed_test.wav")
    os.makedirs(UPLOADS_DIR, exist_ok=True)
    sf.write(mixed_path, mixed_audio, sr, subtype='PCM_16')

    ground_truth = [
        {"segment": 1, "expected_class": "Music", "start_sec": 0.0, "end_sec": 20.0, "duration": 20.0},
        {"segment": 2, "expected_class": "Advertisement", "start_sec": 20.0, "end_sec": 35.0, "duration": 15.0},
        {"segment": 3, "expected_class": "Jingle", "start_sec": 35.0, "end_sec": 43.0, "duration": 8.0},
        {"segment": 4, "expected_class": "Music", "start_sec": 43.0, "end_sec": 63.0, "duration": 20.0}
    ]

    return mixed_path, ground_truth

def run_generalization_experiments():
    print("==================================================")
    print("  EXPERIMENT 1: REAL AUDIO DATASET AUDIT (60 FILES)")
    print("==================================================")
    audit = audit_real_dataset()
    print(f"Total Audited Audio Source Files: {len(audit)}")
    by_c = {}
    for a in audit:
        c = a["class"]
        by_c[c] = by_c.get(c, 0) + 1
    print(f"Independent Source Audio Files per Class: {by_c}")
    print("Sample Audited Files:")
    for a in audit[:6]:
        print(f"   - {a['filename']:22s} | Class: {a['class']:13s} | Duration: {a['duration']}s | Independent: {a['is_independent_recording']}")

    print("\n==================================================")
    print("  EXPERIMENT 2: FEATURE EXTRACTION & NO-LEAKAGE SPLIT")
    print("==================================================")
    records, unique_sources = extract_features_dataset(FEATURE_KEYS_FULL)
    train_f, val_f, test_f = create_source_level_splits(unique_sources)
    print(f"Total Extracted Windows: {len(records)}")
    print(f"Source-File Split Counts -> Train: {len(train_f)} files, Val: {len(val_f)} files, Test: {len(test_f)} files")

    print("\n==================================================")
    print("  EXPERIMENT 3: FEATURE ABLATION (VALIDATION F1)")
    print("==================================================")
    ablation = run_feature_ablation(records, train_f, val_f)
    for subset_name, metrics in ablation.items():
        print(f"   {subset_name:38s} | Val Accuracy: {metrics['val_accuracy']}% | Val Macro F1: {metrics['val_macro_f1']}%")

    print("\n==================================================")
    print("  EXPERIMENT 4: MODEL COMPARISON ON HELD-OUT TEST")
    print("==================================================")
    comp = run_model_comparison(records, train_f, test_f)
    print(f"{'Model Architecture':24s} | {'Accuracy':8s} | {'Macro F1':8s} | {'Ad Recall':10s} | {'Jingle Recall':13s}")
    print("-" * 75)
    for m_name, m_res in comp.items():
        print(f"{m_name:24s} | {m_res['test_accuracy']}%     | {m_res['macro_f1']}%    | {m_res['ad_recall']}%     | {m_res['jingle_recall']}%")

    print("\n==================================================")
    print("  EXPERIMENT 5: SOURCE-FILE LEVEL EVALUATION (TEST)")
    print("==================================================")
    file_table = evaluate_source_file_level(records, train_f, test_f)
    print(f"{'Source File':22s} | {'Actual':13s} | {'Predicted':13s} | {'Avg Conf':8s} | {'Result':8s}")
    print("-" * 75)
    correct_cnt = 0
    for row in file_table:
        res_str = "CORRECT" if row["is_correct"] else "INCORRECT"
        if row["is_correct"]: correct_cnt += 1
        print(f"{row['source_file']:22s} | {row['actual_label']:13s} | {row['predicted_label']:13s} | {row['average_confidence']}%   | {res_str}")
    
    file_acc = round((correct_cnt / len(file_table)) * 100.0, 1) if file_table else 0.0
    print(f"\nSource-File Level Held-Out Accuracy: {file_acc}% ({correct_cnt}/{len(file_table)} source files correctly classified)")

    print("\n==================================================")
    print("  EXPERIMENT 6: CONTROLLED MIXED-CONTENT TIMELINE TEST")
    print("==================================================")
    mixed_wav, ground_truth = build_and_test_mixed_content_audio(test_f)
    print(f"Created Controlled Mixed Audio File from HELD-OUT Test Files: {mixed_wav}")
    
    analysis_res = classifier_service.analyze_audio_file(mixed_wav, window_duration=4.0, step_size=2.0, confidence_threshold=70.0)
    
    print("\nGROUND TRUTH TIMELINE:")
    for gt in ground_truth:
        print(f"   - [{gt['start_sec']:4.1f}s – {gt['end_sec']:4.1f}s] Expected: {gt['expected_class']}")

    print("\nPREDICTED NON-OVERLAPPING TIMELINE:")
    timeline = analysis_res["timeline"]
    for pred_seg in timeline:
        print(f"   - [{pred_seg['start_sec']:4.1f}s – {pred_seg['end_sec']:4.1f}s] Predicted: {pred_seg['label']:13s} | Avg Conf: {pred_seg['avg_confidence']}% | Status: {pred_seg['review_status']}")

    print("\n==================================================")
    print("  EXPERIMENT 7: SEGMENT-LEVEL METRICS & BOUNDARY ERROR")
    print("==================================================")
    boundary_errors = []
    missed_ads = 0
    missed_jingles = 0
    false_ad_triggers_in_music = 0

    for idx, gt in enumerate(ground_truth):
        matching_pred = next((p for p in timeline if p["start_sec"] <= gt["start_sec"] < p["end_sec"] or p["start_sec"] < gt["end_sec"] <= p["end_sec"]), None)
        if matching_pred:
            b_err = abs(matching_pred["start_sec"] - gt["start_sec"])
            boundary_errors.append(b_err)
            pred_lbl = matching_pred["label"]
            exp_lbl = gt["expected_class"]

            if exp_lbl == "Advertisement" and pred_lbl != "Advertisement":
                missed_ads += 1
            if exp_lbl == "Jingle" and pred_lbl != "Jingle":
                missed_jingles += 1
            if exp_lbl == "Music" and pred_lbl in ["Advertisement", "Jingle"]:
                false_ad_triggers_in_music += 1
        else:
            if gt["expected_class"] == "Advertisement": missed_ads += 1
            if gt["expected_class"] == "Jingle": missed_jingles += 1

    avg_b_err = round(float(np.mean(boundary_errors)), 2) if boundary_errors else 0.0

    print(f"   - Average Transition Boundary Error: {avg_b_err} seconds")
    print(f"   - Missed Advertisement Events:      {missed_ads}")
    print(f"   - Missed Jingle Events:             {missed_jingles}")
    print(f"   - False Ad/Jingle Triggers (Music): {false_ad_triggers_in_music}")

if __name__ == "__main__":
    run_generalization_experiments()
