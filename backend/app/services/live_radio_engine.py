from typing import Dict

from app.services.radio_intelligence_pipeline import (
    RadioIntelligencePipeline
)

from app.services.switching_service import (
    SwitchingController
)
from app.services.tuner_service import (
    SoftwareTuner
)

class LiveRadioEngine:
    """
    End-to-end multi-station radio intelligence.

    Each station:
        continuous audio
            ->
        ML classification

    All synchronized station predictions:
        ->
    SwitchingController
        ->
    Stay / Switch / Return / Rescan
    """

    def __init__(
        self,
        stations: Dict[str, Dict]
    ):

        if "Station_A" not in stations:
            raise ValueError(
                "Station_A primary station required."
            )

        self.stations = stations

        self.pipelines = {
            station_id:
                RadioIntelligencePipeline(
                    source_id=station_id
                )
            for station_id in stations
        }

        self.controller = (
            SwitchingController(
                cooldown_seconds=10.0,
                confidence_threshold=60.0,
                history_size=3,
                required_votes=2,
                minimum_candidate_score=65.0
            )
        )

        self.controller.start_live_session(
            list(stations.keys())
        )
        self.tuner = SoftwareTuner(
        stations=self.stations,
        initial_station="Station_A"
        )

    def process_synchronized_chunks(
        self,
        audio_chunks: Dict,
        sample_rates: Dict
    ) -> Dict:
        """
        Feed one synchronized piece of audio
        from every available station.

        Recommended input chunk <= 1 second.
        """

        outputs = {}

        for station_id in self.stations:

            if station_id not in audio_chunks:
                raise ValueError(
                    f"Missing audio chunk for "
                    f"{station_id}"
                )

            outputs[station_id] = (
                self.pipelines[
                    station_id
                ].process_audio_chunk(
                    audio=audio_chunks[
                        station_id
                    ],
                    input_sample_rate=
                        sample_rates[
                            station_id
                        ]
                )
            )

        result_lists = {
            station_id:
                outputs[
                    station_id
                ]["results"]
            for station_id in self.stations
        }

        available_counts = [
            len(results)
            for results
            in result_lists.values()
        ]

        # Not enough buffered audio yet.
        if not available_counts or min(
            available_counts
        ) == 0:

            return {
                "decision_ready": False,
                "decisions": [],
                "active_station":
                    self.controller.
                    active_station_id,
                "tuner_state":
                    self.tuner.get_state()
            }

        decision_count = min(
            available_counts
        )

        decisions = []

        for index in range(
            decision_count
        ):

            station_states = {}

            timestamps = []

            for station_id in self.stations:

                result = result_lists[
                    station_id
                ][index]

                station_states[
                    station_id
                ] = {
                    "name":
                        self.stations[
                            station_id
                        ].get(
                            "name",
                            station_id
                        ),

                    "label":
                        result[
                            "prediction"
                        ],

                    "confidence":
                        result[
                            "confidence"
                        ]
                }

                timestamps.append(
                    result["end_sec"]
                )

            timestamp_sec = max(
                timestamps
            )

            decision = (           self.controller.
                process_live_snapshot(
                    station_states=
                        station_states,

                    timestamp_sec=
                        timestamp_sec
                )
            )
            tuner_event = None

            if decision["switch_executed"]:

             tuner_event = self.tuner.tune(
             station_id=
             decision[
                "selected_station"
             ],

             timestamp_sec=
             timestamp_sec
             )

            decision["tuner_event"] = (
             tuner_event
             )
            decisions.append(
                decision
            )

        return {
            "decision_ready":
                True,

            "decisions":
                decisions,

            "active_station":
                self.controller.
                active_station_id,

            "tuner_state":
                 self.tuner.get_state()
        }


    def reset(self):

        for pipeline in (
            self.pipelines.values()
        ):
            pipeline.reset()

        self.controller.start_live_session(
            list(
                self.stations.keys()
            )
        )
        self.tuner.reset()