import os
import csv
import uuid
import datetime
from typing import List, Dict, Tuple, Optional
import soundfile as sf
import librosa
import numpy as np
from app.schemas.dataset import ALLOWED_CLASSES, derive_binary_label

# Directory Constants
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATASET_DIR = os.path.join(BASE_DIR, "dataset")
UPLOADS_DIR = os.path.join(DATASET_DIR, "uploads")
CLIPS_DIR = os.path.join(DATASET_DIR, "clips")
UNLABELLED_DIR = os.path.join(CLIPS_DIR, "unlabelled")
METADATA_FILE = os.path.join(DATASET_DIR, "metadata.csv")

CSV_HEADERS = [
    "clip_id", "file_path", "original_upload", "station_name", "source_name",
    "start_time_seconds", "end_time_seconds", "duration_seconds", "sample_rate",
    "channels", "multiclass_label", "binary_label", "split", "annotation_status",
    "annotator", "notes", "created_at"
]

def init_dataset_structure():
    """Ensure dataset directories and metadata.csv exist."""
    os.makedirs(UPLOADS_DIR, exist_ok=True)
    os.makedirs(UNLABELLED_DIR, exist_ok=True)
    for cls in ALLOWED_CLASSES:
        os.makedirs(os.path.join(CLIPS_DIR, cls), exist_ok=True)

    if not os.path.exists(METADATA_FILE):
        with open(METADATA_FILE, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(CSV_HEADERS)

def get_audio_info(file_path: str) -> Tuple[float, int, int]:
    """Extract duration, sample rate, and channels from audio file."""
    try:
        info = sf.info(file_path)
        return float(info.duration), int(info.samplerate), int(info.channels)
    except Exception:
        y, sr = librosa.load(file_path, sr=None, mono=False)
        duration = librosa.get_duration(y=y, sr=sr)
        channels = 1 if y.ndim == 1 else y.shape[0]
        return float(duration), int(sr), int(channels)

def split_audio_into_clips(
    upload_id: str,
    original_filepath: str,
    original_filename: str,
    clip_duration_sec: float = 8.0,
    overlap_sec: float = 0.0,
    station_name: str = "Unknown Station",
    source_name: str = "Radio Capture"
) -> List[Dict]:
    """
    Convert 44.1kHz Stereo input audio into normalized 16kHz Mono 16-bit PCM WAV clips (default 8s).
    """
    init_dataset_structure()
    
    # Load audio & resample to 16kHz Mono
    y, sr = librosa.load(original_filepath, sr=16000, mono=True)
    total_duration = len(y) / sr
    
    step_sec = clip_duration_sec - overlap_sec
    if step_sec <= 0:
        step_sec = clip_duration_sec

    generated_clips = []
    start_sec = 0.0

    while start_sec < total_duration:
        end_sec = min(start_sec + clip_duration_sec, total_duration)
        clip_dur = end_sec - start_sec

        if clip_dur < 3.0 and len(generated_clips) > 0:
            break

        start_sample = int(start_sec * sr)
        end_sample = int(end_sec * sr)
        audio_chunk = y[start_sample:end_sample]

        clip_id = f"clip_{uuid.uuid4().hex[:8]}"
        clip_filename = f"{clip_id}.wav"
        clip_filepath = os.path.join(UNLABELLED_DIR, clip_filename)

        # Save 16kHz Mono PCM_16 WAV clip
        sf.write(clip_filepath, audio_chunk, samplerate=16000, subtype='PCM_16')

        now_str = datetime.datetime.now().isoformat()
        rel_path = os.path.relpath(clip_filepath, BASE_DIR).replace("\\", "/")

        clip_record = {
            "clip_id": clip_id,
            "file_path": rel_path,
            "original_upload": original_filename,
            "station_name": station_name,
            "source_name": source_name,
            "start_time_seconds": round(start_sec, 2),
            "end_time_seconds": round(end_sec, 2),
            "duration_seconds": round(clip_dur, 2),
            "sample_rate": 16000,
            "channels": 1,
            "multiclass_label": "unlabelled",
            "binary_label": "unlabelled",
            "split": "unassigned",
            "annotation_status": "unlabelled",
            "annotator": "student",
            "notes": "",
            "created_at": now_str
        }

        append_clip_metadata(clip_record)
        generated_clips.append(clip_record)

        start_sec += step_sec

    return generated_clips

def append_clip_metadata(clip_record: Dict):
    """Append single record to metadata.csv."""
    init_dataset_structure()
    with open(METADATA_FILE, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
        writer.writerow(clip_record)

def read_all_metadata() -> List[Dict]:
    """Read metadata.csv."""
    init_dataset_structure()
    if not os.path.exists(METADATA_FILE):
        return []
    with open(METADATA_FILE, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader)

def update_all_metadata(records: List[Dict]):
    """Overwrite metadata.csv."""
    init_dataset_structure()
    with open(METADATA_FILE, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
        writer.writeheader()
        writer.writerows(records)

def label_clip(
    clip_id: str,
    multiclass_label: str,
    station_name: Optional[str] = None,
    source_name: Optional[str] = None,
    notes: Optional[str] = ""
) -> Dict:
    """Label clip, compute binary label, update CSV and move file."""
    if multiclass_label not in ALLOWED_CLASSES:
        raise ValueError(f"Invalid class label: {multiclass_label}")

    records = read_all_metadata()
    target_record = None

    for rec in records:
        if rec["clip_id"] == clip_id:
            target_record = rec
            break

    if not target_record:
        raise FileNotFoundError(f"Clip {clip_id} not found in metadata.")

    current_filepath = os.path.join(BASE_DIR, target_record["file_path"].replace("/", os.sep))
    if not os.path.exists(current_filepath):
        filename = f"{clip_id}.wav"
        search_dirs = [UNLABELLED_DIR] + [os.path.join(CLIPS_DIR, c) for c in ALLOWED_CLASSES]
        for sdir in search_dirs:
            candidate = os.path.join(sdir, filename)
            if os.path.exists(candidate):
                current_filepath = candidate
                break

    dest_dir = os.path.join(CLIPS_DIR, multiclass_label)
    os.makedirs(dest_dir, exist_ok=True)
    dest_filepath = os.path.join(dest_dir, f"{clip_id}.wav")

    if current_filepath != dest_filepath and os.path.exists(current_filepath):
        os.rename(current_filepath, dest_filepath)

    rel_dest_path = os.path.relpath(dest_filepath, BASE_DIR).replace("\\", "/")
    binary_lbl = derive_binary_label(multiclass_label)

    target_record["file_path"] = rel_dest_path
    target_record["multiclass_label"] = multiclass_label
    target_record["binary_label"] = binary_lbl
    target_record["annotation_status"] = "labelled"
    if station_name:
        target_record["station_name"] = station_name
    if source_name:
        target_record["source_name"] = source_name
    if notes is not None:
        target_record["notes"] = notes

    update_all_metadata(records)
    return target_record

def delete_clip(clip_id: str) -> bool:
    """Safely delete clip file and metadata entry."""
    records = read_all_metadata()
    new_records = []
    deleted = False

    for rec in records:
        if rec["clip_id"] == clip_id:
            filepath = os.path.join(BASE_DIR, rec["file_path"].replace("/", os.sep))
            if os.path.exists(filepath):
                try:
                    os.remove(filepath)
                except Exception:
                    pass
            deleted = True
        else:
            new_records.append(rec)

    if deleted:
        update_all_metadata(new_records)
    return deleted

def calculate_stats() -> Dict:
    """Calculate dataset statistics."""
    records = read_all_metadata()
    uploads = set(r["original_upload"] for r in records if r.get("original_upload"))
    
    total_generated = len(records)
    labelled_records = [r for r in records if r.get("annotation_status") == "labelled"]
    unlabelled_records = [r for r in records if r.get("annotation_status") != "labelled"]

    count_per_class = {c: 0 for c in ALLOWED_CLASSES}
    duration_per_class = {c: 0.0 for c in ALLOWED_CLASSES}

    for r in labelled_records:
        cls = r.get("multiclass_label")
        if cls in count_per_class:
            count_per_class[cls] += 1
            duration_per_class[cls] += float(r.get("duration_seconds", 0.0))

    for c in duration_per_class:
        duration_per_class[c] = round(duration_per_class[c], 2)

    return {
        "total_uploads": len(uploads),
        "total_generated_clips": total_generated,
        "total_labelled_clips": len(labelled_records),
        "total_unlabelled_clips": len(unlabelled_records),
        "count_per_class": count_per_class,
        "duration_per_class": duration_per_class
    }

def assign_dataset_splits() -> List[Dict]:
    """Assign Train (70%), Val (15%), Test (15%) grouped by original upload."""
    records = read_all_metadata()
    if not records:
        return []

    upload_groups = {}
    for rec in records:
        up = rec.get("original_upload", "unknown")
        if up not in upload_groups:
            upload_groups[up] = []
        upload_groups[up].append(rec)

    uploads_list = list(upload_groups.keys())
    np.random.seed(42)
    np.random.shuffle(uploads_list)

    n_uploads = len(uploads_list)
    n_train = max(1, int(0.70 * n_uploads))
    n_val = int(0.15 * n_uploads)

    train_uploads = set(uploads_list[:n_train])
    val_uploads = set(uploads_list[n_train:n_train + n_val])
    test_uploads = set(uploads_list[n_train + n_val:])

    for rec in records:
        up = rec.get("original_upload", "unknown")
        if up in train_uploads:
            rec["split"] = "train"
        elif up in val_uploads:
            rec["split"] = "validation"
        else:
            rec["split"] = "test"

    update_all_metadata(records)
    return records
