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


SCENARIOS = [
    {
        "id": 1,
        "name": "Advertisement -> Safe Alternate",

        "files": {
            "Station_A": "sc1_a.wav",
            "Station_B": "sc1_b.wav",
            "Station_C": "sc1_c.wav"
        },

        "expected_final": "Station_C",
        "expected_switches": 1
    },

    {
        "id": 2,
        "name": "Jingle -> Safe Alternate",

        "files": {
            "Station_A": "sc2_a.wav",
            "Station_B": "sc2_b.wav",
            "Station_C": "sc2_c.wav"
        },

        "expected_final": "Station_B",
        "expected_switches": 1
    },

    {
        "id": 3,
        "name": "No Safe Alternate",

        "files": {
            "Station_A": "sc3_a.wav",
            "Station_B": "sc3_b.wav",
            "Station_C": "sc3_c.wav"
        },

        "expected_final": "Station_A",
        "expected_switches": 0
    },

    {
        "id": 4,
        "name": "Continuous Music / False Switch Protection",

        "files": {
            "Station_A": "sc4_a.wav",
            "Station_B": "sc1_b.wav",
            "Station_C": "sc1_c.wav"
        },

        "expected_final": "Station_A",
        "expected_switches": 0
    },

    {
        "id": 5,
        "name": "Switch + Automatic Return",

        "files": {
            "Station_A": "sc5_a.wav",
            "Station_B": "sc5_b.wav",
            "Station_C": "sc6_c.wav"
        },

        "expected_final": "Station_A",
        "expected_switches": 2
    },

    {
        "id": 6,
        "name": "Alternate Failure + Rescan",

        "files": {
            "Station_A": "sc6_a.wav",
            "Station_B": "sc6_b.wav",
            "Station_C": "sc6_c.wav"
        },

        "expected_final": "Station_C",
        "expected_switches": 2
    }
]


STATION_NAMES = {
    "Station_A": "Radio Mirchi 98.3 (Primary)",
    "Station_B": "Red FM 93.5",
    "Station_C": "Fever FM 104"
}


def run_scenario(config):

    audio = {}
    sample_rates = {}

    stations = {}

    for station_id, filename in (
        config["files"].items()
    ):

        path = os.path.join(
            UPLOADS,
            filename
        )

        if not os.path.exists(path):

            return {
                "passed": False,
                "error":
                    f"Missing file: {filename}"
            }

        y, sr = librosa.load(
            path,
            sr=None,
            mono=False
        )

        audio[station_id] = y

        sample_rates[station_id] = sr

        stations[station_id] = {
            "name":
                STATION_NAMES[
                    station_id
                ]
        }

    engine = LiveRadioEngine(
        stations
    )

    primary_sr = sample_rates[
        "Station_A"
    ]

    chunk_samples = int(
        primary_sr * 0.5
    )

    total_samples = min(
        signal.shape[-1]
        for signal
        in audio.values()
    )

    switches = []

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

            if decision[
                "switch_executed"
            ]:

                switches.append({
                    "timestamp":
                        decision[
                            "timestamp"
                        ],

                    "from":
                        decision[
                            "current_station"
                        ],

                    "to":
                        decision[
                            "selected_station"
                        ],

                    "reason":
                        decision[
                            "reason"
                        ]
                })

    final_station = (
        engine.controller.
        active_station_id
    )

    passed = (
        final_station
        == config["expected_final"]
        and len(switches)
        == config["expected_switches"]
    )

    return {
        "passed":
            passed,

        "final_station":
            final_station,

        "switch_count":
            len(switches),

        "switches":
            switches
    }


def main():

    print()
    print("=" * 68)
    print(
        " FINAL LIVE RADIO ENGINE VALIDATION"
    )
    print("=" * 68)

    passed_count = 0

    for scenario in SCENARIOS:

        print()
        print(
            f"Scenario {scenario['id']}: "
            f"{scenario['name']}"
        )

        result = run_scenario(
            scenario
        )

        if result.get("error"):

            print(
                "  ERROR:",
                result["error"]
            )

            continue

        print(
            "  Final Station:",
            result["final_station"]
        )

        print(
            "  Switches:",
            result["switch_count"]
        )

        for switch in result[
            "switches"
        ]:

            print(
                f"    [{switch['timestamp']}] "
                f"{switch['from']} -> "
                f"{switch['to']}"
            )

        if result["passed"]:

            passed_count += 1

            print(
                "  RESULT: PASS"
            )

        else:

            print(
                "  RESULT: FAIL"
            )

            print(
                "  Expected Final:",
                scenario[
                    "expected_final"
                ]
            )

            print(
                "  Expected Switches:",
                scenario[
                    "expected_switches"
                ]
            )

    print()
    print("=" * 68)

    print(
        f"Passed: {passed_count}/"
        f"{len(SCENARIOS)}"
    )

    print(
        "Success Rate:",
        round(
            passed_count
            / len(SCENARIOS)
            * 100,
            1
        ),
        "%"
    )

    print("=" * 68)


if __name__ == "__main__":
    main()