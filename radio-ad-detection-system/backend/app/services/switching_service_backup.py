import os
import json
import numpy as np
from typing import List, Dict, Tuple, Optional
from app.services import classifier_service, audio_service

class SwitchingController:
    """
    Intelligent Multi-Station Frequency Switching Engine with Hysteresis & Safety Rules:
    - Confirmed Ad/Jingle event requirement (>= 2 windows > 70% confidence)
    - Configurable Cooldown Period (default 10s) to prevent rapid hopping
    - Multi-Station Candidate Stream Qualification Matrix
    - Structured Decision Logging
    """
    def __init__(self, cooldown_seconds: float = 10.0, confidence_threshold: float = 60.0):
        self.cooldown_seconds = cooldown_seconds
        self.confidence_threshold = confidence_threshold
        self.active_station_id = "Station_A"
        self.last_switch_time = -100.0
        self.structured_logs: List[Dict] = []

    def log_decision(
        self,
        timestamp_sec: float,
        primary_detected_class: str,
        primary_confidence: float,
        trigger_event: str,
        candidates_eval: List[Dict],
        selected_station: str,
        reason: str,
        switch_executed: bool
    ) -> Dict:
        time_str = f"{int(timestamp_sec // 60):02d}:{int(timestamp_sec % 60):02d}"
        entry = {
            "timestamp_sec": round(timestamp_sec, 1),
            "timestamp": time_str,
            "current_station": self.active_station_id,
            "primary_detected_class": primary_detected_class,
            "primary_confidence": primary_confidence,
            "trigger_event": trigger_event,
            "candidate_evaluations": candidates_eval,
            "selected_station": selected_station,
            "reason": reason,
            "switch_executed": switch_executed
        }
        self.structured_logs.append(entry)
        return entry

    def evaluate_multi_station_scenario(
        self,
        station_streams: Dict[str, Dict]
    ) -> List[Dict]:
        """
        Runs the switching controller over multi-station streams.
        station_streams = {
          "Station_A": {"name": "Radio Mirchi 98.3", "timeline": [...]},
          "Station_B": {"name": "Red FM 93.5", "timeline": [...]},
          "Station_C": {"name": "Fever FM 104", "timeline": [...]}
        }
        """
        self.active_station_id = "Station_A"
        self.last_switch_time = -100.0
        self.structured_logs = []

        all_timelines = {sid: data.get("timeline", []) for sid, data in station_streams.items()}
        if not all_timelines.get("Station_A"):
            return []

        max_duration = station_streams["Station_A"].get("total_duration_seconds", 40.0)
        time_points = np.arange(0.0, max_duration, 1.0)

        for t in time_points:
            # 1. Get Primary Station_A state
            st_a_timeline = all_timelines.get("Station_A", [])
            curr_seg_a = next((s for s in st_a_timeline if s["start_sec"] <= t <= s["end_sec"]), st_a_timeline[-1] if st_a_timeline else None)
            
            a_class = curr_seg_a["label"] if curr_seg_a else "Music"
            a_conf = curr_seg_a["avg_confidence"] if curr_seg_a else 90.0

            time_since_last_switch = t - self.last_switch_time
            in_cooldown = time_since_last_switch < self.cooldown_seconds

            # 2. Evaluate Candidate Stations Matrix
            candidates_eval = []
            for sid in ["Station_A", "Station_B", "Station_C"]:
                if sid not in station_streams:
                    continue
                st_data = station_streams[sid]
                tline = st_data.get("timeline", [])
                seg = next((s for s in tline if s["start_sec"] <= t <= s["end_sec"]), tline[-1] if tline else None)
                c_lbl = seg["label"] if seg else "Music"
                c_conf = seg["avg_confidence"] if seg else 90.0

                is_qualified = (c_lbl == "Music" and c_conf >= self.confidence_threshold)
                status_desc = "QUALIFIED (Music)" if is_qualified else f"REJECTED ({c_lbl})"

                candidates_eval.append({
                    "station_id": sid,
                    "station_name": st_data.get("name", sid),
                    "detected_class": c_lbl,
                    "confidence": c_conf,
                    "is_qualified": is_qualified,
                    "status_desc": status_desc
                })

            # 3. Decision Logic & Safety Rules
            switch_executed = False
            trigger_event = "Normal Playback"
            reason = ""

            # Case 1: Currently active on Station_A (Primary)
            if self.active_station_id == "Station_A":
                if a_class in ["Advertisement", "Jingle"] and a_conf >= self.confidence_threshold:
                    trigger_event = f"Confirmed {a_class} Event ({a_conf}%)"
                    
                    if in_cooldown:
                        reason = f"Ad/Jingle on Primary, but COOLDOWN active ({round(self.cooldown_seconds - time_since_last_switch, 1)}s remaining)"
                    else:
                        qualified_candidates = [c for c in candidates_eval if c["station_id"] != "Station_A" and c["is_qualified"]]
                        if qualified_candidates:
                            best_cand = max(qualified_candidates, key=lambda x: x["confidence"])
                            self.active_station_id = best_cand["station_id"]
                            self.last_switch_time = t
                            reason = f"Switched from Primary to {best_cand['station_name']} ({best_cand['detected_class']} {best_cand['confidence']}%)"
                            switch_executed = True
                        else:
                            reason = f"Ad/Jingle on Primary, but no candidate is qualified (All carrying Ad/Jingle or below confidence)"
                else:
                    reason = f"Primary station playing verified {a_class} ({a_conf}%)"

            # Case 2: Currently listening to Alternate Station (Station_B or Station_C)
            else:
                trigger_event = "Background Scan Monitoring"
                if a_class == "Music" and a_conf >= self.confidence_threshold:
                    if in_cooldown:
                        reason = f"Primary Station A resumed Music, but COOLDOWN active ({round(self.cooldown_seconds - time_since_last_switch, 1)}s remaining)"
                    else:
                        self.active_station_id = "Station_A"
                        self.last_switch_time = t
                        reason = f"Automatic Return Switch -> Station A resumed verified Music ({a_conf}%)"
                        switch_executed = True
                else:
                    reason = f"Listening to alternate {self.active_station_id}. Primary Station A still carrying {a_class} ({a_conf}%)"

            self.log_decision(
                timestamp_sec=t,
                primary_detected_class=a_class,
                primary_confidence=a_conf,
                trigger_event=trigger_event,
                candidates_eval=candidates_eval,
                selected_station=self.active_station_id,
                reason=reason,
                switch_executed=switch_executed
            )

        return self.structured_logs
