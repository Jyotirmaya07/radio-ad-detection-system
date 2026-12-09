import os
import uuid
import datetime
import numpy as np
import librosa
import soundfile as sf
from typing import List, Dict, Tuple, Optional
from app.services import feature_service, audio_service, model_service

def format_timestamp(seconds: float) -> str:
    """Format seconds into MM:SS format."""
    mins = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{mins:02d}:{secs:02d}"
def classify_audio_window(
    audio: np.ndarray,
    sr: int = 16000,
    confidence_threshold: float = 70.0
) -> Dict:
    """
    Classify one already-preprocessed audio window.

    This becomes the single shared classification path
    for both file-based and streaming pipelines.
    """

    if audio is None or len(audio) == 0:
        raise ValueError(
            "Audio window is empty."
        )

    # Extract acoustic features
    features = feature_service.extract_audio_features(
        audio,
        sr=sr
    )

    # ML prediction
    (
        display_label,
        confidence,
        raw_key,
        probabilities
    ) = model_service.predict_window_features(
        features
    )

    needs_review = (
        confidence < confidence_threshold
    )

    return {
        "prediction": display_label,
        "raw_class_key": raw_key,
        "confidence": confidence,
        "probabilities": probabilities,
        "needs_review": needs_review,
        "status": (
            "Needs Review"
            if needs_review
            else "Confirmed"
        ),
        "features": features
    }
def resolve_non_overlapping_timeline(
    windows: List[Dict],
    total_duration: float,
    step_size: float = 1.0,
    confidence_threshold: float = 70.0,
    min_durations: Optional[Dict[str, float]] = None
) -> List[Dict]:
    """
    Class-Specific Multi-Resolution Boundary Resolution Algorithm:
    - 1.0s step time-grid resolution for sub-second boundary precision.
    - Class-specific minimum segment constraints:
        * Music: >= 2.0s
        * Advertisement: >= 3.0s
        * Jingle: >= 1.0s (Prevents short jingles from being absorbed into music/ads!)
    - Zero Overlap Guarantee: segment[N].end == segment[N+1].start.
    """
    if not windows or total_duration <= 0:
        return []

    if min_durations is None:
        min_durations = {"Music": 2.0, "Advertisement": 3.0, "Jingle": 1.0}

    # 1. Map predictions to 1.0s time grid
    time_steps = []
    t = 0.0
    while t < total_duration:
        t_end = min(t + step_size, total_duration)
        if t_end - t < 0.2 and len(time_steps) > 0:
            time_steps[-1]["end_sec"] = total_duration
            time_steps[-1]["end_time"] = format_timestamp(total_duration)
            break

        # Find overlapping sliding windows
        overlapping = [w for w in windows if w["start_sec"] <= t < w["end_sec"] or w["start_sec"] < t_end <= w["end_sec"]]
        if not overlapping:
            overlapping = [windows[-1]]

        # Class confidence probabilities
        class_confidences = {}
        for w in overlapping:
            cls = w["prediction"]
            conf = w["confidence"]
            if cls not in class_confidences:
                class_confidences[cls] = []
            class_confidences[cls].append(conf)

        winning_class = max(class_confidences.keys(), key=lambda c: np.mean(class_confidences[c]))
        avg_conf = float(np.mean(class_confidences[winning_class]))

        time_steps.append({
            "start_sec": round(t, 2),
            "end_sec": round(t_end, 2),
            "start_time": format_timestamp(t),
            "end_time": format_timestamp(t_end),
            "prediction": winning_class,
            "confidence": round(avg_conf, 1)
        })

        t += step_size

    # 2. Transition Confirmation & Class-Specific Temporal Filtering
    smoothed_steps = [dict(s) for s in time_steps]
    n_steps = len(time_steps)

    for i in range(1, n_steps - 1):
        prev_cls = time_steps[i-1]["prediction"]
        curr_cls = time_steps[i]["prediction"]
        next_cls = time_steps[i+1]["prediction"]

        # Jingle Sensitivity Rule: Preserve short Jingle stingers even if 1-2 steps long
        if curr_cls == "Jingle" and time_steps[i]["confidence"] >= 50.0:
            continue

        # Single transient spike smoothing for Music/Ad
        if prev_cls == next_cls and curr_cls != prev_cls:
            smoothed_steps[i]["prediction"] = prev_cls

    # 3. Merge contiguous time steps into Non-Overlapping Timeline Segments
    final_segments = []
    first = smoothed_steps[0]

    curr_seg = {
        "segment_id": f"seg_{uuid.uuid4().hex[:6]}",
        "label": first["prediction"],
        "start_sec": first["start_sec"],
        "end_sec": first["end_sec"],
        "start_time": first["start_time"],
        "end_time": first["end_time"],
        "confidences": [first["confidence"]],
        "window_count": 1
    }

    for step in smoothed_steps[1:]:
        if step["prediction"] == curr_seg["label"]:
            curr_seg["end_sec"] = step["end_sec"]
            curr_seg["end_time"] = step["end_time"]
            curr_seg["confidences"].append(step["confidence"])
            curr_seg["window_count"] += 1
        else:
            # Finalize segment
            avg_c = round(float(np.mean(curr_seg["confidences"])), 1)
            dur = curr_seg["end_sec"] - curr_seg["start_sec"]
            
            # Enforce Class-Specific Minimum Segment Duration
            min_req = min_durations.get(curr_seg["label"], 2.0)
            if dur >= min_req or len(final_segments) == 0:
                curr_seg["avg_confidence"] = avg_c
                curr_seg["needs_review"] = avg_c < confidence_threshold
                curr_seg["review_status"] = "Needs Review" if curr_seg["needs_review"] else "Confirmed"
                final_segments.append(curr_seg)

                curr_seg = {
                    "segment_id": f"seg_{uuid.uuid4().hex[:6]}",
                    "label": step["prediction"],
                    "start_sec": step["start_sec"],
                    "end_sec": step["end_sec"],
                    "start_time": step["start_time"],
                    "end_time": step["end_time"],
                    "confidences": [step["confidence"]],
                    "window_count": 1
                }
            else:
                # Merge short segment into adjacent segment if below minimum duration
                if final_segments:
                    final_segments[-1]["end_sec"] = step["end_sec"]
                    final_segments[-1]["end_time"] = step["end_time"]
                    final_segments[-1]["confidences"].append(step["confidence"])

    # Finalize last segment
    avg_c = round(float(np.mean(curr_seg["confidences"])), 1)
    curr_seg["avg_confidence"] = avg_c
    curr_seg["needs_review"] = avg_c < confidence_threshold
    curr_seg["review_status"] = "Needs Review" if curr_seg["needs_review"] else "Confirmed"
    final_segments.append(curr_seg)

    return final_segments

def analyze_audio_file(
    file_path: str,
    window_duration: float = 2.0,
    step_size: float = 1.0,
    confidence_threshold: float = 70.0
) -> Dict:
    """
    Real Automatic Audio Analysis Pipeline:
    Raw Audio -> 16kHz Mono Preprocessing -> Sliding Windowing (2.0s duration, 1.0s step) -> Feature Extraction -> Trained Scikit-Learn Model -> Non-Overlapping Timeline
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Audio file not found: {file_path}")

    # Load audio 16kHz mono PCM
    y, sr = librosa.load(file_path, sr=16000, mono=True)
    total_duration = float(len(y) / sr)

    windows = []
    current_time = 0.0

    # 1. Sliding Window Feature Extraction & ML Model Prediction
    while current_time < total_duration:
        end_time = min(current_time + window_duration, total_duration)
        start_sample = int(current_time * sr)
        end_sample = int(end_time * sr)
        chunk = y[start_sample:end_sample]

        if len(chunk) < int(0.5 * sr) and len(windows) > 0:
            break

        window_result = classify_audio_window(
          audio=chunk,
          sr=sr,
          confidence_threshold=confidence_threshold
         )

        snippet_id = f"win_{uuid.uuid4().hex[:8]}"

        windows.append({
            "snippet_id": snippet_id,
            "start_sec": round(current_time, 2),
            "end_sec": round(end_time, 2),
            "start_time": format_timestamp(current_time),
            "end_time": format_timestamp(end_time),
            "duration": round(end_time - current_time, 2),
            "prediction": window_result["prediction"],
            "raw_class_key": window_result["raw_class_key"],
            "confidence": window_result["confidence"],
            "probabilities": window_result["probabilities"],
            "needs_review": window_result["needs_review"],
            "status": window_result["status"],
            "features": window_result["features"]
        })

        current_time += step_size

    # 2. Non-Overlapping Boundary Resolution & Merging (1.0s step resolution)
    final_non_overlapping_timeline = resolve_non_overlapping_timeline(
        windows=windows,
        total_duration=total_duration,
        step_size=step_size,
        confidence_threshold=confidence_threshold,
        min_durations={"Music": 2.0, "Advertisement": 3.0, "Jingle": 1.0}
    )

    return {
        "filename": os.path.basename(file_path),
        "total_duration_seconds": round(total_duration, 2),
        "total_windows_analyzed": len(windows),
        "model_used": "RandomForestClassifier (Scikit-Learn Ensemble)",
        "features_extracted_per_window": len(feature_service.extract_audio_features(np.zeros(16000, dtype=np.float32), sr=16000)),
        "windows": windows,
        "timeline": final_non_overlapping_timeline
    }

def record_human_correction(
    file_path: str,
    start_sec: float,
    end_sec: float,
    corrected_label: str,
    notes: str = "User Timeline Correction"
) -> Dict:
    """
    Save user human correction into metadata.csv with annotator="human_verified" for retraining.
    """
    valid_labels = {"music_song": "Music", "advertisement": "Advertisement", "promotional_jingle": "Jingle"}
    if corrected_label not in valid_labels and corrected_label not in valid_labels.values():
        raise ValueError(f"Invalid label '{corrected_label}'. Allowed: Music, Advertisement, Jingle")

    db_label = corrected_label if corrected_label in valid_labels else [k for k, v in valid_labels.items() if v == corrected_label][0]

    audio_service.init_dataset_structure()
    y, sr = librosa.load(file_path, sr=16000, mono=True)
    
    start_sample = int(start_sec * sr)
    end_sample = int(end_sec * sr)
    chunk = y[start_sample:end_sample]

    clip_id = f"corr_{uuid.uuid4().hex[:8]}"
    dest_dir = os.path.join(audio_service.CLIPS_DIR, db_label)
    os.makedirs(dest_dir, exist_ok=True)
    
    clip_filename = f"{clip_id}.wav"
    clip_filepath = os.path.join(dest_dir, clip_filename)
    sf.write(clip_filepath, chunk, samplerate=16000, subtype='PCM_16')

    rel_path = os.path.relpath(clip_filepath, audio_service.BASE_DIR).replace("\\", "/")
    binary_label = "ad_content" if db_label in ["advertisement", "promotional_jingle"] else "non_ad_content"

    clip_record = {
        "clip_id": clip_id,
        "file_path": rel_path,
        "original_upload": os.path.basename(file_path),
        "station_name": "Timeline Review Station",
        "source_name": "Manual Review Correction",
        "start_time_seconds": round(start_sec, 2),
        "end_time_seconds": round(end_sec, 2),
        "duration_seconds": round(end_sec - start_sec, 2),
        "sample_rate": 16000,
        "channels": 1,
        "multiclass_label": db_label,
        "binary_label": binary_label,
        "split": "train",
        "annotation_status": "labelled",
        "annotator": "human_verified",
        "notes": notes,
        "created_at": datetime.datetime.now().isoformat()
    }

    audio_service.append_clip_metadata(clip_record)
    return clip_record
