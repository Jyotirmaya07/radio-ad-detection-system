import os
import io
import soundfile as sf
import numpy as np
from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)

def test_full_dataset_pipeline():
    print("=== TESTING DATASET BUILDER PIPELINE ===")

    # 1. Create a 10-second synthetic 16kHz mono WAV file in memory
    sr = 16000
    duration = 10.0
    t = np.linspace(0, duration, int(sr * duration), False)
    audio_data = 0.5 * np.sin(2 * np.pi * 440 * t)  # 440 Hz Sine wave

    byte_io = io.BytesIO()
    sf.write(byte_io, audio_data, sr, format='WAV', subtype='PCM_16')
    byte_io.seek(0)

    # 2. Test POST /api/dataset/upload
    files = {"file": ("test_recording.wav", byte_io.read(), "audio/wav")}
    data = {"station_name": "Radio Mirchi 98.3", "source_name": "Test Suite"}
    upload_res = client.post("/api/dataset/upload", files=files, data=data)
    
    print("POST /api/dataset/upload:", upload_res.status_code, upload_res.json())
    assert upload_res.status_code == 200
    upload_info = upload_res.json()
    upload_id = upload_info["upload_id"]

    # 3. Test POST /api/dataset/split (clip_duration = 5s)
    split_req = {
        "upload_id": upload_id,
        "clip_duration_seconds": 5.0,
        "overlap_seconds": 0.0,
        "station_name": "Radio Mirchi 98.3",
        "source_name": "Test Suite"
    }
    split_res = client.post("/api/dataset/split", json=split_req)
    print("POST /api/dataset/split:", split_res.status_code, split_res.json())
    assert split_res.status_code == 200
    split_info = split_res.json()
    assert split_info["total_clips"] == 2
    clip_id_1 = split_info["clips"][0]["clip_id"]

    # 4. Test GET /api/dataset/clips
    clips_res = client.get("/api/dataset/clips")
    print("GET /api/dataset/clips status:", clips_res.status_code, "count:", len(clips_res.json()["clips"]))
    assert clips_res.status_code == 200

    # 5. Test GET /api/dataset/clips/{clip_id}/audio
    audio_res = client.get(f"/api/dataset/clips/{clip_id_1}/audio")
    print("GET /api/dataset/clips/{clip_id}/audio status:", audio_res.status_code, "bytes:", len(audio_res.content))
    assert audio_res.status_code == 200

    # 6. Test POST /api/dataset/clips/{clip_id}/label
    label_req = {
        "multiclass_label": "advertisement",
        "station_name": "Radio Mirchi 98.3",
        "source_name": "Test Suite",
        "notes": "Synthetic ad sample test"
    }
    label_res = client.post(f"/api/dataset/clips/{clip_id_1}/label", json=label_req)
    print("POST /api/dataset/clips/{clip_id}/label:", label_res.status_code, label_res.json())
    assert label_res.status_code == 200
    assert label_res.json()["clip"]["binary_label"] == "ad_content"

    # 7. Test GET /api/dataset/stats
    stats_res = client.get("/api/dataset/stats")
    print("GET /api/dataset/stats:", stats_res.status_code, stats_res.json())
    assert stats_res.status_code == 200
    assert stats_res.json()["count_per_class"]["advertisement"] == 1

    # 8. Test POST /api/dataset/assign-splits
    splits_res = client.post("/api/dataset/assign-splits")
    print("POST /api/dataset/assign-splits:", splits_res.status_code, splits_res.json())
    assert splits_res.status_code == 200

    # 9. Test GET /api/dataset/metadata/export
    export_res = client.get("/api/dataset/metadata/export")
    print("GET /api/dataset/metadata/export status:", export_res.status_code, "CSV lines:", len(export_res.text.splitlines()))
    assert export_res.status_code == 200

    print("=== ALL DATASET ENDPOINTS VERIFIED SUCCESSFULLY ===")

if __name__ == "__main__":
    test_full_dataset_pipeline()
