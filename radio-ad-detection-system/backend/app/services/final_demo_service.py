import os
import librosa

from app.services import audio_service

from app.services.live_radio_engine import (
    LiveRadioEngine
)


FINAL_DEMO_STATIONS = {
    "Station_A": {
        "name":
            "Radio Mirchi 98.3 (Primary)",

        "frequency":
            "98.3 MHz",

        "file":
            "sc1_a.wav"
    },

    "Station_B": {
        "name":
            "Red FM 93.5",

        "frequency":
            "93.5 MHz",

        "file":
            "sc1_b.wav"
    },

    "Station_C": {
        "name":
            "Fever FM 104",

        "frequency":
            "104.0 MHz",

        "file":
            "sc1_c.wav"
    }
}


def run_final_live_demo():

    audio = {}
    sample_rates = {}

    # ---------------------------------------
    # Load synchronized station sources
    # ---------------------------------------

    for station_id, config in (
        FINAL_DEMO_STATIONS.items()
    ):

        path = os.path.join(
            audio_service.UPLOADS_DIR,
            config["file"]
        )

        if not os.path.exists(path):

            raise FileNotFoundError(
                f"Missing demo stream: {path}"
            )

        y, sr = librosa.load(
            path,
            sr=None,
            mono=False
        )

        audio[station_id] = y
        sample_rates[station_id] = sr


    # ---------------------------------------
    # Start final intelligence engine
    # ---------------------------------------

    engine = LiveRadioEngine(
        FINAL_DEMO_STATIONS
    )


    chunk_seconds = 0.5

    primary_sr = sample_rates[
        "Station_A"
    ]

    chunk_samples = int(
        primary_sr * chunk_seconds
    )


    total_samples = min(
        signal.shape[-1]
        for signal in audio.values()
    )


    decisions = []

    switch_events = []


    # ---------------------------------------
    # Continuous synchronized stream loop
    # ---------------------------------------

    for start in range(
        0,
        total_samples,
        chunk_samples
    ):

        end = min(
            start + chunk_samples,
            total_samples
        )

        chunks = {}

        for station_id, signal in (
            audio.items()
        ):

            if signal.ndim == 1:

                chunks[
                    station_id
                ] = signal[
                    start:end
                ]

            else:

                chunks[
                    station_id
                ] = signal[
                    :,
                    start:end
                ]


        output = (
            engine.process_synchronized_chunks(
                audio_chunks=chunks,
                sample_rates=sample_rates
            )
        )


        for decision in output[
            "decisions"
        ]:

            decisions.append(
                decision
            )

            if decision[
                "switch_executed"
            ]:

                switch_events.append(
                    decision
                )


    tuner_state = (
        engine.tuner.get_state()
    )


    return {
        "status":
            "success",

        "engine":
            "Final Live Radio Intelligence Engine",

        "input_mode":
            (
                "Synchronized prerecorded station "
                "streams fed continuously in "
                "0.5-second chunks"
            ),

        "classification":
            {
                "model":
                    "RandomForestClassifier",

                "window_seconds":
                    2.0,

                "stride_seconds":
                    1.0,

                "classes":
                    [
                        "Music",
                        "Advertisement",
                        "Jingle"
                    ]
            },

        "automation":
            {
                "history_frames":
                    3,

                "required_votes":
                    2,

                "evidence_threshold":
                    60.0,

                "cooldown_seconds":
                    10.0
            },

        "stations":
            FINAL_DEMO_STATIONS,

        "summary":
            {
                "total_decisions":
                    len(decisions),

                "total_switches":
                    len(switch_events),

                "final_station":
                    engine.controller.
                    active_station_id
            },

        "tuner_state":
            tuner_state,

        "switch_events":
            switch_events,

        "decision_log":
            decisions
    }