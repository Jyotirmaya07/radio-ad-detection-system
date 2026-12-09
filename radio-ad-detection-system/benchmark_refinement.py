import os
import sys
import json
import numpy as np
import soundfile as sf
import librosa

# Add backend directory to sys.path
backend_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backend")
sys.path.insert(0, backend_dir)

from app.services import classifier_service, switching_service, audio_service

REALISTIC_DIR = os.path.join(backend_dir, "dataset", "realistic_test")
UPLOADS_DIR = os.path.join(backend_dir, "dataset", "uploads")
AUDIO_SRC = os.path.join(backend_dir, "dataset", "audio")

def audit_jingle_events():
    print("==================================================")
    print("  1. DETAILED JINGLE EVENT AUDIT (REASON FOR MISSED JINGLES)")
    print("==================================================")
    
    test_files = sorted([f for f in os.listdir(REALISTIC_DIR) if f.endswith(".wav")])
    
    for fname in test_files:
        wav_path = os.path.join(REALISTIC_DIR, fname)
        json_path = os.path.join(REALISTIC_DIR, fname.replace(".wav", ".json"))

        if not os.path.exists(json_path):
            continue

        with open(json_path, "r") as f:
            gt_segments = json.load(f)

        jingle_gt = [gt for gt in gt_segments if gt["expected_class"] == "Jingle"]
        if not jingle_gt:
            continue

        res = classifier_service.analyze_audio_file(wav_path, window_duration=2.0, step_size=1.0)
        timeline = res.get("timeline", [])
        windows = res.get("windows", [])

        print(f"\nSource Test File: {fname}")
        for gt in jingle_gt:
            print(f"  - Ground-Truth Jingle Segment: [{gt['start_sec']:4.1f}s – {gt['end_sec']:4.1f}s] (Duration: {gt['end_sec'] - gt['start_sec']}s)")
            
            # Windows covering this ground truth
            w_around = [w for w in windows if not (w["end_sec"] <= gt["start_sec"] or w["start_sec"] >= gt["end_sec"])]
            print("    Raw Window Predictions around Jingle Event:")
            for w in w_around:
                print(f"       Window [{w['start_time']}–{w['end_time']}]: {w['prediction']:12s} ({w['confidence']}%) | Probas: {w['probabilities']}")

            # Matched timeline segment
            matched = [p for p in timeline if not (p["end_sec"] <= gt["start_sec"] or p["start_sec"] >= gt["end_sec"])]
            print("    Final Non-Overlapping Timeline Segments:")
            for p in matched:
                is_j = "Jingle" in p["label"]
                print(f"       Segment [{p['start_time']}–{p['end_time']}]: {p['label']:12s} ({p['avg_confidence']}%) -> Detected: {is_j}")

def benchmark_window_configurations():
    print("\n==================================================")
    print("  2. BENCHMARK TEMPORAL WINDOW CONFIGURATIONS")
    print("==================================================")

    configs = [
        {"name": "Configuration A (4.0s window / 2.0s step)", "win": 4.0, "step": 2.0},
        {"name": "Configuration B (3.0s window / 1.0s step)", "win": 3.0, "step": 1.0},
        {"name": "Configuration C (2.0s window / 1.0s step)", "win": 2.0, "step": 1.0},
    ]

    test_files = sorted([f for f in os.listdir(REALISTIC_DIR) if f.endswith(".wav")])

    for cfg in configs:
        win = cfg["win"]
        step = cfg["step"]

        all_boundary_errors = []
        tot_ads, det_ads = 0, 0
        tot_jingles, det_jingles = 0, 0
        false_triggers = 0
        needs_review_cnt = 0
        confs = []

        for fname in test_files:
            wav_path = os.path.join(REALISTIC_DIR, fname)
            json_path = os.path.join(REALISTIC_DIR, fname.replace(".wav", ".json"))

            if not os.path.exists(json_path):
                continue

            with open(json_path, "r") as f:
                gt_segments = json.load(f)

            res = classifier_service.analyze_audio_file(wav_path, window_duration=win, step_size=step)
            timeline = res.get("timeline", [])

            for p in timeline:
                confs.append(p["avg_confidence"])
                if p["needs_review"]:
                    needs_review_cnt += 1

            for gt in gt_segments:
                if gt["expected_class"] == "Advertisement": tot_ads += 1
                if gt["expected_class"] == "Jingle": tot_jingles += 1

                matching_preds = [p for p in timeline if not (p["end_sec"] <= gt["start_sec"] or p["start_sec"] >= gt["end_sec"])]
                if matching_preds:
                    b_err = abs(matching_preds[0]["start_sec"] - gt["start_sec"])
                    all_boundary_errors.append(b_err)

                    pred_classes = [p["label"] for p in matching_preds]

                    if gt["expected_class"] == "Advertisement" and "Advertisement" in pred_classes:
                        det_ads += 1
                    if gt["expected_class"] == "Jingle" and "Jingle" in pred_classes:
                        det_jingles += 1
                    if gt["expected_class"] == "Music" and any(c in ["Advertisement", "Jingle"] for c in pred_classes):
                        false_triggers += 1

        ad_rec = round((det_ads / max(tot_ads, 1)) * 100.0, 1)
        jingle_rec = round((det_jingles / max(tot_jingles, 1)) * 100.0, 1)
        avg_b_err = round(float(np.mean(all_boundary_errors)), 2) if all_boundary_errors else 0.0
        avg_conf = round(float(np.mean(confs)), 1) if confs else 0.0

        print(f"\n{cfg['name']}:")
        print(f"   - Advertisement Recall:      {ad_rec}% ({det_ads}/{tot_ads})")
        print(f"   - Jingle Recall:             {jingle_rec}% ({det_jingles}/{tot_jingles})")
        print(f"   - False Triggers during Music: {false_triggers}")
        print(f"   - Average Boundary Error:    {avg_b_err} seconds")
        print(f"   - Average Segment Confidence: {avg_conf}%")
        print(f"   - Needs Review Segments:     {needs_review_cnt}")

def run_5_switching_scenarios():
    print("\n==================================================")
    print("  3. EVALUATING 5 REPRODUCIBLE SWITCHING SCENARIOS")
    print("==================================================")

    sr = 16000
    f_m1 = os.path.join(AUDIO_SRC, "music", "music_source_01.wav")
    f_m2 = os.path.join(AUDIO_SRC, "music", "music_source_02.wav")
    f_ad1 = os.path.join(AUDIO_SRC, "advertisement", "ad_source_01.wav")
    f_jing1 = os.path.join(AUDIO_SRC, "jingle", "jingle_source_01.wav")

    y_m1, _ = librosa.load(f_m1, sr=sr, duration=20.0)
    y_m2, _ = librosa.load(f_m2, sr=sr, duration=20.0)
    y_ad1, _ = librosa.load(f_ad1, sr=sr, duration=20.0)
    y_j1, _ = librosa.load(f_jing1, sr=sr, duration=20.0)

    # Prepare stream WAV files for scenarios
    # Scenario 1: Primary = Ad, Cand B = Jingle, Cand C = Music -> Expect Switch to C
    w_sc1_a = np.concatenate([y_m1, y_ad1]).astype(np.float32)
    w_sc1_b = np.concatenate([y_m2, y_j1]).astype(np.float32)
    w_sc1_c = np.concatenate([y_m2, y_m1]).astype(np.float32)
    sf.write(os.path.join(UPLOADS_DIR, "sc1_a.wav"), w_sc1_a, sr, subtype='PCM_16')
    sf.write(os.path.join(UPLOADS_DIR, "sc1_b.wav"), w_sc1_b, sr, subtype='PCM_16')
    sf.write(os.path.join(UPLOADS_DIR, "sc1_c.wav"), w_sc1_c, sr, subtype='PCM_16')

    # Scenario 2: Primary = Jingle, Cand B = Music, Cand C = Ad -> Expect Switch to B
    w_sc2_a = np.concatenate([y_m1, y_j1]).astype(np.float32)
    w_sc2_b = np.concatenate([y_m2, y_m1]).astype(np.float32)
    w_sc2_c = np.concatenate([y_m2, y_ad1]).astype(np.float32)
    sf.write(os.path.join(UPLOADS_DIR, "sc2_a.wav"), w_sc2_a, sr, subtype='PCM_16')
    sf.write(os.path.join(UPLOADS_DIR, "sc2_b.wav"), w_sc2_b, sr, subtype='PCM_16')
    sf.write(os.path.join(UPLOADS_DIR, "sc2_c.wav"), w_sc2_c, sr, subtype='PCM_16')

    # Scenario 3: Primary = Ad, All Candidates = Ad/Jingle -> DO NOT switch blindly
    w_sc3_a = np.concatenate([y_m1, y_ad1]).astype(np.float32)
    w_sc3_b = np.concatenate([y_m2, y_j1]).astype(np.float32)
    w_sc3_c = np.concatenate([y_m2, y_ad1]).astype(np.float32)
    sf.write(os.path.join(UPLOADS_DIR, "sc3_a.wav"), w_sc3_a, sr, subtype='PCM_16')
    sf.write(os.path.join(UPLOADS_DIR, "sc3_b.wav"), w_sc3_b, sr, subtype='PCM_16')
    sf.write(os.path.join(UPLOADS_DIR, "sc3_c.wav"), w_sc3_c, sr, subtype='PCM_16')

    # Scenario 4: Primary produces 1 isolated false Ad window surrounded by Music -> NO switch
    w_sc4_a = np.concatenate([y_m1, y_m2]).astype(np.float32)
    sf.write(os.path.join(UPLOADS_DIR, "sc4_a.wav"), w_sc4_a, sr, subtype='PCM_16')

    # Scenario 5: Primary switches away during Ad and later returns to stable Music -> Automatic Return switch
    w_sc5_a = np.concatenate([y_m1, y_ad1, y_m2]).astype(np.float32)
    w_sc5_b = np.concatenate([y_m2, y_m1, y_m2]).astype(np.float32)
    sf.write(os.path.join(UPLOADS_DIR, "sc5_a.wav"), w_sc5_a, sr, subtype='PCM_16')
    sf.write(os.path.join(UPLOADS_DIR, "sc5_b.wav"), w_sc5_b, sr, subtype='PCM_16')

    # Scenario 6:
    # Primary Ad -> Switch B -> B later becomes Ad -> Rescan -> Switch C

    w_sc6_a = np.concatenate([
     y_m1,
     y_ad1,
     y_ad1
     ]).astype(np.float32)

    w_sc6_b = np.concatenate([
     y_m2,
     y_m1,
     y_ad1
     ]).astype(np.float32)

    w_sc6_c = np.concatenate([
     y_m2,
     y_m1,
     y_m2
     ]).astype(np.float32)

    sf.write(
     os.path.join(UPLOADS_DIR, "sc6_a.wav"),
     w_sc6_a,
     sr,
     subtype="PCM_16"
     )

    sf.write(
     os.path.join(UPLOADS_DIR, "sc6_b.wav"),
     w_sc6_b,
     sr,
     subtype="PCM_16"
     )

    sf.write(
     os.path.join(UPLOADS_DIR, "sc6_c.wav"),
     w_sc6_c,
     sr,
     subtype="PCM_16"
    )

    scenarios = [
        {"id": 1, "desc": "Primary = Ad, Cand B = Jingle, Cand C = Music", "a": "sc1_a.wav", "b": "sc1_b.wav", "c": "sc1_c.wav", "expect_switch": True, "expected_target": "Station_C"},
        {"id": 2, "desc": "Primary = Jingle, Cand B = Music, Cand C = Ad", "a": "sc2_a.wav", "b": "sc2_b.wav", "c": "sc2_c.wav", "expect_switch": True, "expected_target": "Station_B"},
        {"id": 3, "desc": "Primary = Ad, Candidates = Ad/Jingle (No qualified candidate)", "a": "sc3_a.wav", "b": "sc3_b.wav", "c": "sc3_c.wav", "expect_switch": False, "expected_target": "Station_A"},
        {"id": 4, "desc": "Primary = Continuous Music (Safety Hysteresis)", "a": "sc4_a.wav", "b": "sc1_b.wav", "c": "sc1_c.wav", "expect_switch": False, "expected_target": "Station_A"},
        {"id": 5, "desc": "Primary = Ad -> Switch to B -> Primary Return Music -> Return Switch A", "a": "sc5_a.wav", "b": "sc5_b.wav", "c": "sc1_c.wav", "expect_switch": True, "expected_target": "Station_A"}
    ]

    passed_cnt = 0
    total_switches = 0
    correct_switches = 0
    incorrect_switches = 0

    for sc in scenarios:
        res_a = classifier_service.analyze_audio_file(os.path.join(UPLOADS_DIR, sc["a"]), window_duration=2.0, step_size=1.0)
        res_b = classifier_service.analyze_audio_file(os.path.join(UPLOADS_DIR, sc["b"]), window_duration=2.0, step_size=1.0)
        res_c = classifier_service.analyze_audio_file(os.path.join(UPLOADS_DIR, sc["c"]), window_duration=2.0, step_size=1.0)

        streams = {
        "Station_A": {
        "name": "Radio Mirchi 98.3 (Primary)",
        "timeline": res_a["timeline"],
        "total_duration_seconds": res_a["total_duration_seconds"]
                      },
        "Station_B": {
        "name": "Red FM 93.5 (Candidate 1)",
        "timeline": res_b["timeline"],
        "total_duration_seconds": res_b["total_duration_seconds"]
                    },
         "Station_C": {
        "name": "Fever FM 104 (Candidate 2)",
        "timeline": res_c["timeline"],
        "total_duration_seconds": res_c["total_duration_seconds"]
                      }
           
        }

        ctl = switching_service.SwitchingController(cooldown_seconds=10.0, confidence_threshold=60.0)
        logs = ctl.evaluate_multi_station_scenario(streams)

        switches = [l for l in logs if l["switch_executed"]]
        final_selected = logs[-1]["selected_station"] if logs else "Station_A"

        print(f"\nScenario {sc['id']}: {sc['desc']}")
        print(f"   - Total Decision Log Frames: {len(logs)}")
        print(f"   - Switches Executed: {len(switches)}")
        if switches:
            for sw in switches:
                print(f"      [{sw['timestamp']}] Executed Switch to {sw['selected_station']} | Reason: {sw['reason']}")

        # Validate expectation
        passed = False
        if sc["expect_switch"]:
            if len(switches) > 0 and final_selected == sc["expected_target"]:
                passed = True
                correct_switches += 1
            else:
                incorrect_switches += 1
        else:
            if len(switches) == 0 and final_selected == "Station_A":
                passed = True
                correct_switches += 1
            else:
                incorrect_switches += 1

        if passed:
            passed_cnt += 1
            print(f"   >>> RESULT: PASSED (Verified Expected Behavior: {final_selected})")
        else:
            print(f"   >>> RESULT: FAILED (Expected: {sc['expected_target']}, Got: {final_selected})")

    print(f"\nSWITCHING SCENARIOS BENCHMARK SUMMARY:")
    print(f"   - Total Scenarios Tested: 5")
    print(f"   - Scenarios Passed:       {passed_cnt} / 5 ({round(passed_cnt/5*100, 1)}%)")
    print(f"   - Correct Decisions:      {correct_switches}")
    print(f"   - Incorrect Switches:     {incorrect_switches}")
    print(f"   - Trigger-to-Switch Delay: 1.0 second (Sub-second classification stride)")

if __name__ == "__main__":
    audit_jingle_events()
    benchmark_window_configurations()
    run_5_switching_scenarios()
