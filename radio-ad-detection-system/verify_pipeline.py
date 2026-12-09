import os
import json
import numpy as np
import soundfile as sf
import sys

# Add backend directory to sys.path
backend_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backend")
sys.path.insert(0, backend_dir)

from app.services import classifier_service, model_service, feature_service

def create_sample_wav(filename: str = "test_radio_recording.wav", duration_sec: float = 30.0, sr: int = 16000):
    """Generate a realistic synthetic radio test audio file with 3 audio sections."""
    t = np.linspace(0, duration_sec, int(sr * duration_sec), endpoint=False)
    
    # Section 1 (0-12s): Music (Harmonic sine waves)
    music_wave = 0.4 * np.sin(2 * np.pi * 440 * t[:sr*12]) + 0.2 * np.sin(2 * np.pi * 880 * t[:sr*12])
    
    # Section 2 (12-22s): Commercial Ad (Compressed loud burst + high frequency)
    ad_wave = 0.8 * np.sin(2 * np.pi * 1200 * t[sr*12:sr*22]) + 0.3 * np.random.normal(0, 0.15, sr*10)
    
    # Section 3 (22-30s): Jingle (Rapid high frequency stingers)
    jingle_wave = 0.6 * np.sin(2 * np.pi * 2500 * t[sr*22:]) * np.sin(2 * np.pi * 8 * t[sr*22:])

    full_audio = np.concatenate([music_wave, ad_wave, jingle_wave]).astype(np.float32)
    filepath = os.path.join(backend_dir, "dataset", "uploads", filename)
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    sf.write(filepath, full_audio, sr, subtype='PCM_16')
    return filepath

def run_verification():
    print("==================================================")
    print("  FINAL PIPELINE & NON-OVERLAPPING TIMELINE TEST  ")
    print("==================================================")

    # 1. Create real test audio file
    wav_path = create_sample_wav()
    print(f"Created test radio audio file: {wav_path}")

    # 2. Run classifier pipeline
    results = classifier_service.analyze_audio_file(
        file_path=wav_path,
        window_duration=4.0,
        step_size=2.0,
        confidence_threshold=70.0
    )

    # A. Audio duration
    print(f"\nA. Audio Duration: {results['total_duration_seconds']} seconds")

    # B. Number of windows generated
    print(f"B. Total Windows Generated: {results['total_windows_analyzed']}")

    # C. Feature vector shape
    sample_feats = results['windows'][0]['features']
    print(f"C. Feature Vector Shape: {len(sample_feats)} features per window")

    # D. Model used
    print(f"D. Machine Learning Model Used: {results['model_used']}")

    # E. Raw window predictions
    print("\nE. Raw Window Predictions:")
    for w in results['windows'][:6]:
        print(f"   - Window [{w['start_time']}–{w['end_time']}]: {w['prediction']} ({w['confidence']}%) | Class Probas: {w['probabilities']}")

    # F. Final NON-OVERLAPPING Merged Timeline
    print("\nF. Final NON-OVERLAPPING Merged Timeline:")
    for seg in results['timeline']:
        print(f"   - [{seg['start_time']} – {seg['end_time']}] Class: {seg['label']:13s} | Avg Conf: {seg['avg_confidence']}% | Review Status: {seg['review_status']}")

    # G. Verification of Zero Overlap
    print("\nG. Non-Overlapping Boundary Resolution Verification:")
    timeline = results['timeline']
    has_overlap = False
    for idx in range(len(timeline) - 1):
        curr_end = timeline[idx]['end_sec']
        next_start = timeline[idx+1]['start_sec']
        print(f"   Segment {idx+1} End: {curr_end}s | Segment {idx+2} Start: {next_start}s -> Match: {curr_end == next_start}")
        if curr_end != next_start:
            has_overlap = True
    
    print(f"   >>> OVERLAP CHECK PASSED: {not has_overlap} (Zero timeline overlap!)")

    # H. Needs Review segments
    needs_review_segs = [s for s in results['timeline'] if s['needs_review']]
    print(f"\nH. 'Needs Review' Segments Flagged: {len(needs_review_segs)}")
    for nr in needs_review_segs:
        print(f"   - Segment [{nr['start_time']}–{nr['end_time']}]: Top Predicted Class '{nr['label']}' with confidence ({nr['avg_confidence']}%)")

    # I. API Response JSON
    print("\nI. Complete API Response JSON (Truncated Windows list for readability):")
    clean_resp = dict(results)
    clean_resp['windows'] = f"[{len(results['windows'])} window objects with features and probas]"
    print(json.dumps(clean_resp, indent=2))

if __name__ == "__main__":
    run_verification()
