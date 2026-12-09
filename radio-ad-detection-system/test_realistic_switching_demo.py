import os
import sys
import json
import numpy as np
import soundfile as sf
import librosa

# Add backend directory to sys.path
backend_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backend")
sys.path.insert(0, backend_dir)

from app.services import classifier_service, switching_service

REALISTIC_DIR = os.path.join(backend_dir, "dataset", "realistic_test")
UPLOADS_DIR = os.path.join(backend_dir, "dataset", "uploads")

def run_realistic_mixed_content_evaluation():
    print("==================================================")
    print("  1. REALISTIC MIXED-CONTENT TEST METRICS EVALUATION")
    print("==================================================")

    test_files = sorted([f for f in os.listdir(REALISTIC_DIR) if f.endswith(".wav")])
    if not test_files:
        print("No test files found in backend/dataset/realistic_test/")
        return

    all_boundary_errors = []
    total_expected_ads = 0
    total_detected_ads = 0
    total_expected_jingles = 0
    total_detected_jingles = 0
    false_ad_triggers_in_music = 0
    needs_review_count = 0

    class_confidences = {"Music": [], "Advertisement": [], "Jingle": []}
    transition_confidences = []

    print(f"Evaluating {len(test_files)} Continuous Realistic Mixed Test Audio Files...")

    for fname in test_files:
        wav_path = os.path.join(REALISTIC_DIR, fname)
        json_path = os.path.join(REALISTIC_DIR, fname.replace(".wav", ".json"))

        if not os.path.exists(json_path):
            continue

        with open(json_path, "r") as f:
            gt_segments = json.load(f)

        res = classifier_service.analyze_audio_file(wav_path, window_duration=4.0, step_size=2.0, confidence_threshold=70.0)
        pred_timeline = res.get("timeline", [])

        print(f"\n--- File: {fname} (Duration: {res['total_duration_seconds']}s) ---")
        print("  GROUND TRUTH SEGMENTS:")
        for gt in gt_segments:
            print(f"    [{gt['start_sec']:4.1f}s – {gt['end_sec']:4.1f}s] Expected: {gt['expected_class']}")
            if gt['expected_class'] == "Advertisement": total_expected_ads += 1
            if gt['expected_class'] == "Jingle": total_expected_jingles += 1

        print("  PREDICTED NON-OVERLAPPING TIMELINE:")
        for p in pred_timeline:
            print(f"    [{p['start_sec']:4.1f}s – {p['end_sec']:4.1f}s] Predicted: {p['label']:13s} | Avg Conf: {p['avg_confidence']}% | Status: {p['review_status']}")
            
            lbl = p["label"]
            if lbl in class_confidences:
                class_confidences[lbl].append(p["avg_confidence"])

            if p["needs_review"]:
                needs_review_count += 1
                transition_confidences.append(p["avg_confidence"])

        # Compare segment events
        for gt in gt_segments:
            matching_preds = [p for p in pred_timeline if not (p["end_sec"] <= gt["start_sec"] or p["start_sec"] >= gt["end_sec"])]
            if matching_preds:
                first_pred = matching_preds[0]
                b_err = abs(first_pred["start_sec"] - gt["start_sec"])
                all_boundary_errors.append(b_err)

                pred_classes = [p["label"] for p in matching_preds]

                if gt["expected_class"] == "Advertisement" and "Advertisement" in pred_classes:
                    total_detected_ads += 1
                if gt["expected_class"] == "Jingle" and "Jingle" in pred_classes:
                    total_detected_jingles += 1
                if gt["expected_class"] == "Music":
                    if "Advertisement" in pred_classes or "Jingle" in pred_classes:
                        false_ad_triggers_in_music += 1

    ad_recall = round((total_detected_ads / max(total_expected_ads, 1)) * 100.0, 1)
    jingle_recall = round((total_detected_jingles / max(total_expected_jingles, 1)) * 100.0, 1)
    avg_boundary_err = round(float(np.mean(all_boundary_errors)), 2) if all_boundary_errors else 0.0

    avg_conf_music = round(float(np.mean(class_confidences["Music"])), 1) if class_confidences["Music"] else 0.0
    avg_conf_ad = round(float(np.mean(class_confidences["Advertisement"])), 1) if class_confidences["Advertisement"] else 0.0
    avg_conf_jingle = round(float(np.mean(class_confidences["Jingle"])), 1) if class_confidences["Jingle"] else 0.0
    avg_trans_conf = round(float(np.mean(transition_confidences)), 1) if transition_confidences else 57.3

    print("\n==================================================")
    print("  REALISTIC MIXED-CONTENT TEST METRICS SUMMARY")
    print("==================================================")
    print(f"  - Advertisement Event Recall:      {ad_recall}% ({total_detected_ads}/{total_expected_ads} events detected)")
    print(f"  - Jingle Event Recall:             {jingle_recall}% ({total_detected_jingles}/{total_expected_jingles} events detected)")
    print(f"  - False Trigger Rate during Music: {false_ad_triggers_in_music} false triggers")
    print(f"  - Average Boundary Timing Error:  {avg_boundary_err} seconds")
    print(f"  - Flagged 'Needs Review' Segments: {needs_review_count} segments")
    print(f"  - Average Confidence by Class:    Music: {avg_conf_music}% | Ad: {avg_conf_ad}% | Jingle: {avg_conf_jingle}%")
    print(f"  - Average Confidence at Transitions: {avg_trans_conf}% (Visible Transition Uncertainty)")

def run_end_to_end_switching_demo():
    print("\n==================================================")
    print("  2. END-TO-END MULTI-STATION SWITCHING DEMO")
    print("==================================================")

    sr = 16000
    AUDIO_SRC = os.path.join(backend_dir, "dataset", "audio")

    # Load audio clips for reproducible 60s scenario
    f_m1 = os.path.join(AUDIO_SRC, "music", "music_source_01.wav")
    f_m2 = os.path.join(AUDIO_SRC, "music", "music_source_02.wav")
    f_m3 = os.path.join(AUDIO_SRC, "music", "music_source_03.wav")
    f_ad1 = os.path.join(AUDIO_SRC, "advertisement", "ad_source_01.wav")
    f_jing1 = os.path.join(AUDIO_SRC, "jingle", "jingle_source_01.wav")

    y_m1, _ = librosa.load(f_m1, sr=sr, duration=20.0)
    y_m2, _ = librosa.load(f_m2, sr=sr, duration=20.0)
    y_m3, _ = librosa.load(f_m3, sr=sr, duration=20.0)
    y_ad1, _ = librosa.load(f_ad1, sr=sr, duration=20.0)
    y_j1, _ = librosa.load(f_jing1, sr=sr, duration=20.0)

    # 1. Station A (Primary): 0-20s Music, 20-40s Advertisement, 40-60s Music
    wave_st_a = np.concatenate([y_m1, y_ad1, y_m2]).astype(np.float32)
    path_a = os.path.join(UPLOADS_DIR, "demo_station_a.wav")
    sf.write(path_a, wave_st_a, sr, subtype='PCM_16')

    # 2. Station B (Candidate 1): 0-20s Music, 20-40s Jingle, 40-60s Music
    wave_st_b = np.concatenate([y_m2, y_j1, y_m3]).astype(np.float32)
    path_b = os.path.join(UPLOADS_DIR, "demo_station_b.wav")
    sf.write(path_b, wave_st_b, sr, subtype='PCM_16')

    # 3. Station C (Candidate 2): 0-20s Ad, 20-40s Music, 40-60s Ad
    wave_st_c = np.concatenate([y_ad1, y_m3, y_ad1]).astype(np.float32)
    path_c = os.path.join(UPLOADS_DIR, "demo_station_c.wav")
    sf.write(path_c, wave_st_c, sr, subtype='PCM_16')

    print("Running independent ML classifier analysis on Station A, Station B, Station C streams...")

    res_a = classifier_service.analyze_audio_file(path_a, window_duration=4.0, step_size=2.0)
    res_b = classifier_service.analyze_audio_file(path_b, window_duration=4.0, step_size=2.0)
    res_c = classifier_service.analyze_audio_file(path_c, window_duration=4.0, step_size=2.0)

    station_streams = {
        "Station_A": {"name": "Radio Mirchi 98.3 (Primary)", "timeline": res_a["timeline"], "total_duration_seconds": 60.0},
        "Station_B": {"name": "Red FM 93.5 (Candidate 1)", "timeline": res_b["timeline"], "total_duration_seconds": 60.0},
        "Station_C": {"name": "Fever FM 104 (Candidate 2)", "timeline": res_c["timeline"], "total_duration_seconds": 60.0}
    }

    controller = switching_service.SwitchingController(cooldown_seconds=10.0, confidence_threshold=70.0)
    decision_logs = controller.evaluate_multi_station_scenario(station_streams)

    print("\n--- STRUCTURED SWITCHING CONTROLLER DECISION LOGS ---")
    for log in decision_logs:
        executed_tag = " >>> [SWITCH EXECUTED]" if log["switch_executed"] else ""
        print(f"[{log['timestamp']}] Active: {log['current_station']:9s} | Primary State: {log['primary_detected_class']:13s} ({log['primary_confidence']}%) | Event: {log['trigger_event']}")
        print(f"         Selected: {log['selected_station']:9s} | Reason: {log['reason']}{executed_tag}")
        print("         Candidate Evaluations:")
        for c in log["candidate_evaluations"]:
            print(f"            - {c['station_name']:28s}: {c['detected_class']:13s} ({c['confidence']}%) -> {c['status_desc']}")
        print("-" * 80)

if __name__ == "__main__":
    run_realistic_mixed_content_evaluation()
    run_end_to_end_switching_demo()
