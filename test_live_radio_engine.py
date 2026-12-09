import os
import sys
import librosa


PROJECT_ROOT = os.path.dirname(
    os.path.abspath(__file__)
)

BACKEND_DIR = os.path.join(
    PROJECT_ROOT,
    "backend"
)

sys.path.insert(
    0,
    BACKEND_DIR
)


from app.services.live_radio_engine import (
    LiveRadioEngine
)


UPLOADS = os.path.join(
    BACKEND_DIR,
    "dataset",
    "uploads"
)


STATIONS = {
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

def main():

    audio = {}
    sample_rates = {}

    # ---------------------------------------
    # Load all synchronized station streams
    # ---------------------------------------

    for station_id, config in STATIONS.items():

        path = os.path.join(
            UPLOADS,
            config["file"]
        )

        y, sr = librosa.load(
            path,
            sr=None,
            mono=False
        )

        audio[station_id] = y
        sample_rates[station_id] = sr


    # ---------------------------------------
    # Start final live radio engine
    # ---------------------------------------

    engine = LiveRadioEngine(
        STATIONS
    )


    # Feed audio in 0.5 second pieces.
    # This simulates continuously arriving
    # radio audio.
    chunk_seconds = 0.5

    primary_sr = sample_rates[
        "Station_A"
    ]

    chunk_samples = int(
        primary_sr * chunk_seconds
    )


    # Use common available duration
    total_samples = min(
        signal.shape[-1]
        for signal in audio.values()
    )


    print()
    print("=" * 60)
    print(
        " LIVE RADIO INTELLIGENCE ENGINE"
    )
    print("=" * 60)


    switch_count = 0


    # ---------------------------------------
    # CONTINUOUS RADIO LOOP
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


        # Build synchronized incoming chunk
        # for every station.
        for station_id, signal in audio.items():

            if signal.ndim == 1:

                chunks[station_id] = (
                    signal[start:end]
                )

            else:

                chunks[station_id] = (
                    signal[:, start:end]
                )


        # -----------------------------------
        # Feed chunks into final engine
        # -----------------------------------

        output = (
            engine.process_synchronized_chunks(
                audio_chunks=chunks,
                sample_rates=sample_rates
            )
        )


        # IMPORTANT:
        # This loop MUST remain inside the
        # outer chunk loop.
        for decision in output[
            "decisions"
        ]:

            state = decision[
                "automation_state"
            ]


            # --------------------------------
            # Show important intelligence states
            # --------------------------------

            if (
                decision[
                    "switch_executed"
                ]
                or state in {
                    "CONFIRMING_INTERRUPTION",
                    "SCANNING_CANDIDATES",
                    "PRIMARY_RECOVERY_CONFIRMING",
                    "RETURNED_TO_PRIMARY",
                    "RESCANNING_ALTERNATES"
                }
            ):

                print(
                    f"[{decision['timestamp']}] "
                    f"{state}"
                )

                print(
                    "  Primary:",
                    decision[
                        "primary_detected_class"
                    ],
                    decision[
                        "primary_confidence"
                    ],
                    "%"
                )

                print(
                    "  Selected:",
                    decision[
                        "selected_station"
                    ]
                )

                print(
                    "  Reason:",
                    decision[
                        "reason"
                    ]
                )


            # --------------------------------
            # Physical/software tuner command
            # --------------------------------

            if decision[
                "switch_executed"
            ]:

                switch_count += 1

                tuner_event = (
                    decision.get(
                        "tuner_event"
                    )
                )

                if tuner_event:

                    print(
                        "  TUNER COMMAND:"
                    )

                    print(
                        f"    "
                        f"{tuner_event['from']} "
                        f"-> "
                        f"{tuner_event['to']}"
                    )

                    print(
                        "  Tuned Frequency:",
                        tuner_event.get(
                            "frequency",
                            "N/A"
                        )
                    )

                    print(
                        "  Output Station:",
                        tuner_event.get(
                            "station_name",
                            tuner_event["to"]
                        )
                    )


            if (
                decision[
                    "switch_executed"
                ]
                or state in {
                    "CONFIRMING_INTERRUPTION",
                    "SCANNING_CANDIDATES",
                    "PRIMARY_RECOVERY_CONFIRMING",
                    "RETURNED_TO_PRIMARY",
                    "RESCANNING_ALTERNATES"
                }
            ):

                print()


    # ---------------------------------------
    # Final state
    # ---------------------------------------

    tuner_state = (
        engine.tuner.get_state()
    )

    print("=" * 60)

    print(
        "Final Station:",
        engine.controller.
        active_station_id
    )

    print(
        "Tuner Output:",
        tuner_state[
            "station_name"
        ],
        "|",
        tuner_state.get(
            "frequency",
            "N/A"
        )
    )

    print(
        "Switches:",
        switch_count
    )

    print(
        "Tuner Commands:",
        tuner_state[
            "total_hardware_commands"
        ]
    )

    print("=" * 60)


if __name__ == "__main__":
    main()