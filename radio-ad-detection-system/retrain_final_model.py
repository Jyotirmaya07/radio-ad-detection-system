import os
import sys
import json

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

from app.services import dataset_service


def main():

    print("=" * 68)
    print(" FINAL RADIO CLASSIFIER RETRAINING")
    print("=" * 68)

    print()
    print("Configuration:")
    print("  Target classes : Music / Advertisement / Jingle")
    print("  Window         : 2.0 seconds")
    print("  Stride         : 1.0 second")
    print("  Split policy   : Source-level")
    print()

    metrics = (
        dataset_service
        .train_and_evaluate_model_no_leakage()
    )

    dataset_summary = metrics.get(
        "dataset_summary",
        {}
    )

    test_metrics = metrics.get(
        "held_out_test_metrics",
        {}
    )

    print("-" * 68)
    print("DATASET")
    print("-" * 68)

    print(
        "Total source files:",
        dataset_summary.get(
            "total_audio_files"
        )
    )

    print(
        "Total windows:",
        dataset_summary.get(
            "total_windows"
        )
    )

    print(
        "Train windows:",
        dataset_summary.get(
            "train_windows_count"
        )
    )

    print(
        "Test windows:",
        dataset_summary.get(
            "test_windows_count"
        )
    )

    print()

    print("-" * 68)
    print("HELD-OUT TEST")
    print("-" * 68)

    print(
        "Accuracy:",
        test_metrics.get(
            "overall_accuracy"
        ),
        "%"
    )

    print()

    print(
        json.dumps(
            test_metrics.get(
                "per_class",
                {}
            ),
            indent=2
        )
    )

    print()
    print("=" * 68)
    print(" MODEL SAVED SUCCESSFULLY")
    print("=" * 68)


if __name__ == "__main__":
    main()