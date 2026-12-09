from collections import Counter, deque
from typing import Dict, List

import numpy as np


class SwitchingController:
    def __init__(
        self,
        cooldown_seconds: float = 10.0,
        confidence_threshold: float = 60.0,
        history_size: int = 3,
        required_votes: int = 2,
        minimum_candidate_score: float = 65.0,
    ):
        self.cooldown_seconds = cooldown_seconds
        self.confidence_threshold = confidence_threshold

        self.history_size = history_size
        self.required_votes = required_votes
        self.minimum_candidate_score = minimum_candidate_score

        self.active_station_id = "Station_A"
        self.last_switch_time = -100.0

        self.structured_logs: List[Dict] = []
        self.history = {}

    def _reset(self, station_ids):
        self.active_station_id = "Station_A"
        self.last_switch_time = -100.0
        self.structured_logs = []

        self.history = {
            sid: deque(maxlen=self.history_size)
            for sid in station_ids
        }

    @staticmethod
    def _segment_at(timeline, t):
        if not timeline:
            return None

        # half-open range avoids wrong segment at exact boundary
        for seg in timeline:
            if seg["start_sec"] <= t < seg["end_sec"]:
                return seg

        return timeline[-1]

    def _push_history(self, station_id, label, confidence):
        self.history[station_id].append({
            "label": label,
            "confidence": float(confidence)
        })

    def _interruption_evidence(self, station_id):
        frames = list(self.history[station_id])

        valid = [
            x for x in frames
            if x["label"] in ["Advertisement", "Jingle"]
            and x["confidence"] >= self.confidence_threshold
        ]

        if valid:
            event = Counter(
                x["label"] for x in valid
            ).most_common(1)[0][0]

            avg_conf = sum(
                x["confidence"] for x in valid
            ) / len(valid)

        else:
            event = None
            avg_conf = 0.0

        return {
            "confirmed": len(valid) >= self.required_votes,
            "votes": len(valid),
            "required_votes": self.required_votes,
            "event": event,
            "avg_confidence": round(avg_conf, 1)
        }

    def _music_evidence(self, station_id):
        frames = list(self.history[station_id])

        valid = [
            x for x in frames
            if x["label"] == "Music"
            and x["confidence"] >= self.confidence_threshold
        ]

        avg_conf = (
            sum(x["confidence"] for x in valid) / len(valid)
            if valid else 0.0
        )

        stability = len(valid) / max(len(frames), 1)

        latest_is_music = (
            len(frames) > 0
            and frames[-1]["label"] == "Music"
            and frames[-1]["confidence"] >= self.confidence_threshold
        )

        score = (
            0.65 * avg_conf
            + 35.0 * stability
        )

        return {
            "confirmed": (
                len(valid) >= self.required_votes
                and latest_is_music
            ),
            "votes": len(valid),
            "avg_confidence": round(avg_conf, 1),
            "stability": round(stability, 2),
            "score": round(score, 1)
        }
    def start_live_session(
    self,
    station_ids
    ):
      """
      Start one continuous radio monitoring session.
      """

      if "Station_A" not in station_ids:
        raise ValueError(
            "Station_A must be the primary station."
        )

      self._reset(station_ids)

      return {
        "status": "ready",
        "active_station":
            self.active_station_id,
        "stations":
            list(station_ids)
       }


    def _ensure_live_history(
    self,
    station_ids
    ):
      """
     Preserve temporal evidence across continuous
     live snapshots.
     """

      if not self.history:
        self.start_live_session(
            station_ids
        )
      return

      for sid in station_ids:

        if sid not in self.history:

            self.history[sid] = deque(
                maxlen=self.history_size
            )


    def process_live_snapshot(
     self,
     station_states: Dict[str, Dict],
     timestamp_sec: float
    ) -> Dict:
     """
     Process one synchronized classifier snapshot.

     station_states example:

     {
        "Station_A": {
            "name": "Radio Mirchi 98.3",
            "label": "Advertisement",
            "confidence": 84.0
        },
        ...
     }

     This is the live equivalent of one iteration
     inside evaluate_multi_station_scenario().
     """

     if "Station_A" not in station_states:
        raise ValueError(
            "Station_A state is required."
        )

     station_ids = list(
        station_states.keys()
     )

     self._ensure_live_history(
        station_ids
     )

     t = float(timestamp_sec)

     states = {}

     # ---------------------------------------
     # 1. Store current classifier states
     # ---------------------------------------

     for sid in station_ids:

        data = station_states[sid]

        label = data.get(
            "label",
            "Unknown"
        )

        confidence = float(
            data.get(
                "confidence",
                0.0
            )
        )

        states[sid] = {
            "label": label,
            "confidence": confidence
        }

        self._push_history(
            sid,
            label,
            confidence
        )

     primary = states["Station_A"]

     primary_event = (
        self._interruption_evidence(
            "Station_A"
        )
      )

     primary_music = (
        self._music_evidence(
            "Station_A"
        )
     )

    # ---------------------------------------
    # 2. Candidate qualification
    # ---------------------------------------

     candidates = []

     for sid in station_ids:

        music = self._music_evidence(
            sid
        )

        qualified = (
            music["confirmed"]
            and music["score"]
            >= self.minimum_candidate_score
        )

        candidates.append({
            "station_id":
                sid,

            "station_name":
                station_states[sid].get(
                    "name",
                    sid
                ),

            "detected_class":
                states[sid]["label"],

            "confidence":
                round(
                    states[sid]["confidence"],
                    1
                ),

            "music_votes":
                music["votes"],

            "stability":
                music["stability"],

            "score":
                music["score"],

            "is_qualified":
                qualified
        })

     previous_station = (
        self.active_station_id
      )

     switch_executed = False

     state = (
        "MONITORING_PRIMARY"
        if previous_station == "Station_A"
        else "LISTENING_ALTERNATE"
     )

     trigger_event = "Normal Playback"

     reason = ""

     cooldown_active = (
        t - self.last_switch_time
        < self.cooldown_seconds
     )

    # ---------------------------------------
    # 3. PRIMARY STATION ACTIVE
    # ---------------------------------------

     if previous_station == "Station_A":

        if primary_event["confirmed"]:

            state = "SCANNING_CANDIDATES"

            trigger_event = (
                f"Confirmed "
                f"{primary_event['event']} "
                f"({primary_event['votes']}/"
                f"{self.history_size} frames)"
            )

            if cooldown_active:

                reason = (
                    "Interruption confirmed, "
                    "but cooldown is active."
                )

            else:

                qualified_candidates = [
                    candidate
                    for candidate in candidates
                    if (
                        candidate["station_id"]
                        != "Station_A"
                        and candidate[
                            "is_qualified"
                        ]
                    )
                ]

                if qualified_candidates:

                    best = max(
                        qualified_candidates,
                        key=lambda x:
                            x["score"]
                    )

                    self.active_station_id = (
                        best["station_id"]
                    )

                    self.last_switch_time = t

                    switch_executed = True

                    state = (
                        "SWITCHED_TO_ALTERNATE"
                    )

                    reason = (
                        f"Automatic switch "
                        f"Station_A -> "
                        f"{best['station_id']}. "
                        f"{primary_event['event']} "
                        f"confirmed. "
                        f"{best['station_name']} "
                        f"selected with Music "
                        f"score "
                        f"{best['score']}/100."
                    )

                else:

                    reason = (
                        "Interruption confirmed, "
                        "but no alternate station "
                        "has stable Music. "
                        "No blind switch."
                    )

        elif primary_event["votes"] > 0:

            state = (
                "CONFIRMING_INTERRUPTION"
            )

            trigger_event = (
                f"Suspected interruption "
                f"({primary_event['votes']}/"
                f"{self.required_votes} votes)"
            )

            reason = (
                "Waiting for temporal "
                "confirmation."
            )

        else:
            if primary["confidence"] < self.confidence_threshold:

               reason = (
                f"Low-confidence {primary['label']} prediction "
                f"({primary['confidence']:.1f}%) ignored. "
                f"Waiting for reliable evidence."
               )

            else:
              reason = (
                f"Primary stable: "
                f"{primary['label']} "
                f"({primary['confidence']:.1f}%)."
            )

    # ---------------------------------------
    # 4. ALTERNATE STATION ACTIVE
    # ---------------------------------------

     else:

        # Primary recovery has priority.
        if primary_music["confirmed"]:

            state = (
                "PRIMARY_RECOVERY_CONFIRMED"
            )

            trigger_event = (
                "Primary Music recovery "
                "confirmed"
            )

            if cooldown_active:

                reason = (
                    "Primary recovered, "
                    "but cooldown is active."
                )

            else:

                self.active_station_id = (
                    "Station_A"
                )

                self.last_switch_time = t

                switch_executed = True

                state = (
                    "RETURNED_TO_PRIMARY"
                )

                reason = (
                    f"Automatic return "
                    f"{previous_station} -> "
                    f"Station_A after stable "
                    f"Music recovery."
                )

        else:

            active_event = (
                self._interruption_evidence(
                    previous_station
                )
            )

            # Current alternate also became unsafe.
            if (
                active_event["confirmed"]
                and not cooldown_active
            ):

                state = (
                    "RESCANNING_ALTERNATES"
                )

                qualified_candidates = [
                    candidate
                    for candidate in candidates
                    if (
                        candidate["station_id"]
                        != previous_station
                        and candidate[
                            "is_qualified"
                        ]
                    )
                ]

                if qualified_candidates:

                    best = max(
                        qualified_candidates,
                        key=lambda x:
                            x["score"]
                    )

                    self.active_station_id = (
                        best["station_id"]
                    )

                    self.last_switch_time = t

                    switch_executed = True

                    reason = (
                        "Current alternate became "
                        "unsuitable. Rescan selected "
                        f"{best['station_name']} "
                        f"with score "
                        f"{best['score']}/100."
                    )

                else:

                    reason = (
                        "Alternate interruption "
                        "confirmed, but no safer "
                        "station is available."
                    )

            elif primary_music["votes"] > 0:

                state = (
                    "PRIMARY_RECOVERY_CONFIRMING"
                )

                reason = (
                    "Primary may be recovering. "
                    "Waiting for stable Music."
                )

            else:

                current = states.get(
                    previous_station,
                    {
                        "label": "Unknown",
                        "confidence": 0.0
                    }
                )

                reason = (
                    f"Listening to "
                    f"{previous_station}: "
                    f"{current['label']} "
                    f"({current['confidence']:.1f}%). "
                    f"Primary monitored "
                    f"in background."
                )

    # ---------------------------------------
    # 5. Structured output
    # ---------------------------------------

     entry = {
        "timestamp_sec":
            round(t, 1),

        "timestamp":
            f"{int(t // 60):02d}:"
            f"{int(t % 60):02d}",

        "automation_state":
            state,

        "current_station":
            previous_station,

        "primary_detected_class":
            primary["label"],

        "primary_confidence":
            round(
                primary["confidence"],
                1
            ),

        "trigger_event":
            trigger_event,

        "candidate_evaluations":
            candidates,

        "selected_station":
            self.active_station_id,

        "reason":
            reason,

        "switch_executed":
            switch_executed,

        "event_confirmation":
            primary_event,

        "primary_recovery":
            primary_music
     }

     self.structured_logs.append(
        entry
     )

     return entry

    def evaluate_multi_station_scenario(
        self,
        station_streams: Dict[str, Dict]
    ) -> List[Dict]:

        station_ids = list(station_streams.keys())

        self._reset(station_ids)

        timelines = {
            sid: station_streams[sid].get("timeline", [])
            for sid in station_ids
        }

        if not timelines.get("Station_A"):
            return []

        max_duration = station_streams["Station_A"].get(
            "total_duration_seconds",
            timelines["Station_A"][-1]["end_sec"]
        )

        for t in np.arange(0.0, max_duration, 1.0):

            t = float(t)

            states = {}

            # --------------------------------------------------
            # 1. Read every station
            # --------------------------------------------------

            for sid in station_ids:

                seg = self._segment_at(
                    timelines.get(sid, []),
                    t
                )

                if seg:
                    label = seg.get("label", "Unknown")
                    confidence = float(
                        seg.get("avg_confidence", 0.0)
                    )
                else:
                    label = "Unknown"
                    confidence = 0.0

                states[sid] = {
                    "label": label,
                    "confidence": confidence
                }

                self._push_history(
                    sid,
                    label,
                    confidence
                )

            primary = states["Station_A"]

            primary_event = self._interruption_evidence(
                "Station_A"
            )

            primary_music = self._music_evidence(
                "Station_A"
            )

            # --------------------------------------------------
            # 2. Score all stations
            # --------------------------------------------------

            candidates = []

            for sid in station_ids:

                music = self._music_evidence(sid)

                qualified = (
                    music["confirmed"]
                    and music["score"]
                    >= self.minimum_candidate_score
                )

                candidates.append({
                    "station_id": sid,
                    "station_name":
                        station_streams[sid].get(
                            "name",
                            sid
                        ),

                    "detected_class":
                        states[sid]["label"],

                    "confidence":
                        round(
                            states[sid]["confidence"],
                            1
                        ),

                    "music_votes":
                        music["votes"],

                    "stability":
                        music["stability"],

                    "score":
                        music["score"],

                    "is_qualified":
                        qualified
                })

            previous_station = self.active_station_id

            switch_executed = False

            state = (
                "MONITORING_PRIMARY"
                if previous_station == "Station_A"
                else "LISTENING_ALTERNATE"
            )

            trigger_event = "Normal Playback"

            reason = ""

            cooldown_active = (
                t - self.last_switch_time
                < self.cooldown_seconds
            )

            # --------------------------------------------------
            # 3. PRIMARY ACTIVE
            # --------------------------------------------------

            if previous_station == "Station_A":

                if primary_event["confirmed"]:

                    state = "SCANNING_CANDIDATES"

                    trigger_event = (
                        f"Confirmed "
                        f"{primary_event['event']} "
                        f"({primary_event['votes']}/"
                        f"{self.history_size} frames)"
                    )

                    if cooldown_active:

                        reason = (
                            "Interruption confirmed, "
                            "but cooldown is active."
                        )

                    else:

                        qualified_candidates = [
                            x for x in candidates
                            if x["station_id"]
                            != "Station_A"
                            and x["is_qualified"]
                        ]

                        if qualified_candidates:

                            best = max(
                                qualified_candidates,
                                key=lambda x: x["score"]
                            )

                            self.active_station_id = (
                                best["station_id"]
                            )

                            self.last_switch_time = t

                            switch_executed = True

                            state = (
                                "SWITCHED_TO_ALTERNATE"
                            )

                            reason = (
                                f"Automatic switch "
                                f"Station_A -> "
                                f"{best['station_id']}. "
                                f"{primary_event['event']} "
                                f"confirmed. "
                                f"{best['station_name']} "
                                f"selected with Music "
                                f"score "
                                f"{best['score']}/100."
                            )

                        else:

                            reason = (
                                "Interruption confirmed, "
                                "but no alternate station "
                                "has stable Music. "
                                "No blind switch."
                            )

                elif primary_event["votes"] > 0:

                    state = (
                        "CONFIRMING_INTERRUPTION"
                    )

                    trigger_event = (
                        f"Suspected interruption "
                        f"({primary_event['votes']}/"
                        f"{self.required_votes} votes)"
                    )

                    reason = (
                        "Waiting for temporal "
                        "confirmation."
                    )

                else:
                    if primary["confidence"] < self.confidence_threshold:

                       reason = (
                            f"Low-confidence {primary['label']} prediction "
                            f"({primary['confidence']:.1f}%) ignored. "
                            f"Waiting for reliable evidence."
                         )

                    else:
                      reason = (
                        f"Primary stable: "
                        f"{primary['label']} "
                        f"({primary['confidence']:.1f}%)."
                    )

            # --------------------------------------------------
            # 4. ALTERNATE ACTIVE
            # --------------------------------------------------

            else:

                # first priority = return to primary
                if primary_music["confirmed"]:

                    state = (
                        "PRIMARY_RECOVERY_CONFIRMED"
                    )

                    trigger_event = (
                        "Primary Music recovery "
                        "confirmed"
                    )

                    if cooldown_active:

                        reason = (
                            "Primary recovered, "
                            "but cooldown is active."
                        )

                    else:

                        self.active_station_id = (
                            "Station_A"
                        )

                        self.last_switch_time = t

                        switch_executed = True

                        state = (
                            "RETURNED_TO_PRIMARY"
                        )

                        reason = (
                            f"Automatic return "
                            f"{previous_station} -> "
                            f"Station_A after stable "
                            f"Music recovery."
                        )

                else:

                    # also monitor current alternate
                    active_event = (
                        self._interruption_evidence(
                            previous_station
                        )
                    )

                    if (
                        active_event["confirmed"]
                        and not cooldown_active
                    ):

                        state = (
                            "RESCANNING_ALTERNATES"
                        )

                        qualified_candidates = [
                            x for x in candidates
                            if x["station_id"]
                            != previous_station
                            and x["is_qualified"]
                        ]

                        if qualified_candidates:

                            best = max(
                                qualified_candidates,
                                key=lambda x: x["score"]
                            )

                            self.active_station_id = (
                                best["station_id"]
                            )

                            self.last_switch_time = t

                            switch_executed = True

                            reason = (
                                "Current alternate "
                                "became unsuitable. "
                                f"Rescan selected "
                                f"{best['station_name']} "
                                f"with score "
                                f"{best['score']}/100."
                            )

                        else:

                            reason = (
                                "Alternate interruption "
                                "detected, but no safer "
                                "station is available."
                            )

                    elif primary_music["votes"] > 0:

                        state = (
                            "PRIMARY_RECOVERY_CONFIRMING"
                        )

                        reason = (
                            "Primary may be recovering. "
                            "Waiting for stable Music."
                        )

                    else:

                        current = states.get(
                            previous_station,
                            {
                                "label": "Unknown",
                                "confidence": 0.0
                            }
                        )

                        reason = (
                            f"Listening to "
                            f"{previous_station}: "
                            f"{current['label']} "
                            f"({current['confidence']:.1f}%). "
                            f"Primary monitored "
                            f"in background."
                        )

            # --------------------------------------------------
            # 5. Explainable structured log
            # --------------------------------------------------

            entry = {

                "timestamp_sec":
                    round(t, 1),

                "timestamp":
                    f"{int(t // 60):02d}:"
                    f"{int(t % 60):02d}",

                "automation_state":
                    state,

                # old fields retained
                "current_station":
                    previous_station,

                "primary_detected_class":
                    primary["label"],

                "primary_confidence":
                    round(
                        primary["confidence"],
                        1
                    ),

                "trigger_event":
                    trigger_event,

                "candidate_evaluations":
                    candidates,

                "selected_station":
                    self.active_station_id,

                "reason":
                    reason,

                "switch_executed":
                    switch_executed,

                # new explainability fields
                "event_confirmation":
                    primary_event,

                "primary_recovery":
                    primary_music
            }

            self.structured_logs.append(entry)

        return self.structured_logs
