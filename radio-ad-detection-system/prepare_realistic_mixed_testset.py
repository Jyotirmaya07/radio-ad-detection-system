import os
import json
import numpy as np
import soundfile as sf
import librosa

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AUDIO_DIR = os.path.join(BASE_DIR, "backend", "dataset", "audio")
REALISTIC_DIR = os.path.join(BASE_DIR, "backend", "dataset", "realistic_test")

def create_realistic_mixed_testset():
    os.makedirs(REALISTIC_DIR, exist_ok=True)
    sr = 16000

    # Retrieve held-out test audio files
    music_f1 = os.path.join(AUDIO_DIR, "music", "music_source_16.wav")
    music_f2 = os.path.join(AUDIO_DIR, "music", "music_source_17.wav")
    music_f3 = os.path.join(AUDIO_DIR, "music", "music_source_18.wav")

    ad_f1 = os.path.join(AUDIO_DIR, "advertisement", "ad_source_16.wav")
    ad_f2 = os.path.join(AUDIO_DIR, "advertisement", "ad_source_17.wav")
    ad_f3 = os.path.join(AUDIO_DIR, "advertisement", "ad_source_18.wav")

    jingle_f1 = os.path.join(AUDIO_DIR, "jingle", "jingle_source_16.wav")
    jingle_f2 = os.path.join(AUDIO_DIR, "jingle", "jingle_source_17.wav")

    y_m1, _ = librosa.load(music_f1, sr=sr)
    y_m2, _ = librosa.load(music_f2, sr=sr)
    y_m3, _ = librosa.load(music_f3, sr=sr)

    y_a1, _ = librosa.load(ad_f1, sr=sr)
    y_a2, _ = librosa.load(ad_f2, sr=sr)
    y_a3, _ = librosa.load(ad_f3, sr=sr)

    y_j1, _ = librosa.load(jingle_f1, sr=sr)
    y_j2, _ = librosa.load(jingle_f2, sr=sr)

    # 1. Stream 01: Music (0-18s) -> Ad (18-35s) -> Jingle (35-42s) -> Music (42-60s)
    wave_01 = np.concatenate([y_m1[:sr*18], y_a1[:sr*17], y_j1[:sr*7], y_m2[:sr*18]]).astype(np.float32)
    gt_01 = [
        {"start_sec": 0.0, "end_sec": 18.0, "expected_class": "Music"},
        {"start_sec": 18.0, "end_sec": 35.0, "expected_class": "Advertisement"},
        {"start_sec": 35.0, "end_sec": 42.0, "expected_class": "Jingle"},
        {"start_sec": 42.0, "end_sec": 60.0, "expected_class": "Music"}
    ]
    sf.write(os.path.join(REALISTIC_DIR, "realistic_stream_01.wav"), wave_01, sr, subtype='PCM_16')
    with open(os.path.join(REALISTIC_DIR, "realistic_stream_01.json"), "w") as f:
        json.dump(gt_01, f, indent=2)

    # 2. Stream 02: Ad (0-20s) -> Ad 2 (20-35s) -> Jingle (35-42s) -> Music (42-55s)
    wave_02 = np.concatenate([y_a1[:sr*20], y_a2[:sr*15], y_j2[:sr*7], y_m1[:sr*13]]).astype(np.float32)
    gt_02 = [
        {"start_sec": 0.0, "end_sec": 35.0, "expected_class": "Advertisement"},
        {"start_sec": 35.0, "end_sec": 42.0, "expected_class": "Jingle"},
        {"start_sec": 42.0, "end_sec": 55.0, "expected_class": "Music"}
    ]
    sf.write(os.path.join(REALISTIC_DIR, "realistic_stream_02.wav"), wave_02, sr, subtype='PCM_16')
    with open(os.path.join(REALISTIC_DIR, "realistic_stream_02.json"), "w") as f:
        json.dump(gt_02, f, indent=2)

    # 3. Stream 03: Music (0-15s) -> Jingle (15-22s) -> Music (22-50s)
    wave_03 = np.concatenate([y_m2[:sr*15], y_j1[:sr*7], y_m3[:sr*28]]).astype(np.float32)
    gt_03 = [
        {"start_sec": 0.0, "end_sec": 15.0, "expected_class": "Music"},
        {"start_sec": 15.0, "end_sec": 22.0, "expected_class": "Jingle"},
        {"start_sec": 22.0, "end_sec": 50.0, "expected_class": "Music"}
    ]
    sf.write(os.path.join(REALISTIC_DIR, "realistic_stream_03.wav"), wave_03, sr, subtype='PCM_16')
    with open(os.path.join(REALISTIC_DIR, "realistic_stream_03.json"), "w") as f:
        json.dump(gt_03, f, indent=2)

    # 4. Stream 04: Music (0-20s) -> Ad (20-40s) -> Music (40-60s)
    wave_04 = np.concatenate([y_m3[:sr*20], y_a3[:sr*20], y_m1[:sr*20]]).astype(np.float32)
    gt_04 = [
        {"start_sec": 0.0, "end_sec": 20.0, "expected_class": "Music"},
        {"start_sec": 20.0, "end_sec": 40.0, "expected_class": "Advertisement"},
        {"start_sec": 40.0, "end_sec": 60.0, "expected_class": "Music"}
    ]
    sf.write(os.path.join(REALISTIC_DIR, "realistic_stream_04.wav"), wave_04, sr, subtype='PCM_16')
    with open(os.path.join(REALISTIC_DIR, "realistic_stream_04.json"), "w") as f:
        json.dump(gt_04, f, indent=2)

    # 5. Stream 05: Ad (0-18s) -> Jingle (18-24s) -> Ad (24-40s) -> Music (40-55s)
    wave_05 = np.concatenate([y_a2[:sr*18], y_j2[:sr*6], y_a3[:sr*16], y_m2[:sr*15]]).astype(np.float32)
    gt_05 = [
        {"start_sec": 0.0, "end_sec": 18.0, "expected_class": "Advertisement"},
        {"start_sec": 18.0, "end_sec": 24.0, "expected_class": "Jingle"},
        {"start_sec": 24.0, "end_sec": 40.0, "expected_class": "Advertisement"},
        {"start_sec": 40.0, "end_sec": 55.0, "expected_class": "Music"}
    ]
    sf.write(os.path.join(REALISTIC_DIR, "realistic_stream_05.wav"), wave_05, sr, subtype='PCM_16')
    with open(os.path.join(REALISTIC_DIR, "realistic_stream_05.json"), "w") as f:
        json.dump(gt_05, f, indent=2)

    print("Created 5 continuous realistic mixed test files with ground truth JSON files in backend/dataset/realistic_test/")

if __name__ == "__main__":
    create_realistic_mixed_testset()
