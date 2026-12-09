import os
import sys
import librosa

# Backend imports enable karne ke liye
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.join(PROJECT_ROOT, "backend")

sys.path.insert(0, BACKEND_DIR)

from app.services.radio_intelligence_pipeline import (
    RadioIntelligencePipeline
)


# Existing scenario audio
AUDIO_FILE = os.path.join(
    BACKEND_DIR,
    "dataset",
    "uploads",
    "sc1_a.wav"
)


def main():

    print("\n========================================")
    print(" RADIO INTELLIGENCE PIPELINE TEST")
    print("========================================\n")

    if not os.path.exists(AUDIO_FILE):
        print("Audio file not found:")
        print(AUDIO_FILE)
        return

    # Load original audio without forcing sample rate.
    audio, sample_rate = librosa.load(
        AUDIO_FILE,
        sr=None,
        mono=False
    )

    print(f"Input file: {os.path.basename(AUDIO_FILE)}")
    print(f"Input sample rate: {sample_rate}")
    print()

    pipeline = RadioIntelligencePipeline(
        source_id="Station_A"
    )

    # Feed audio approximately 0.5 sec at a time
    # to simulate continuously arriving radio audio.
    chunk_samples = int(
        sample_rate * 0.5
    )

    for start in range(
        0,
        audio.shape[-1],
        chunk_samples
    ):

        end = min(
            start + chunk_samples,
            audio.shape[-1]
        )

        if audio.ndim == 1:
            chunk = audio[start:end]
        else:
            chunk = audio[:, start:end]

        output = pipeline.process_audio_chunk(
            audio=chunk,
            input_sample_rate=sample_rate
        )

        for result in output["results"]:

            temporal = result["temporal"]

            print(
                f'{result["start_sec"]:05.1f}'
                f'-{result["end_sec"]:05.1f}s'
                f' | RAW: {result["prediction"]:13s}'
                f' {result["confidence"]:5.1f}%'
                f' | Votes: {temporal["votes"]}'
                f' | CONFIRMED: '
                f'{str(result["confirmed_class"]):13s}'
                f' | {result["action_state"]}'
            )

    print("\n========================================")
    print(" FINAL PIPELINE STATE")
    print("========================================")

    print(
        pipeline.get_state()
    )


if __name__ == "__main__":
    main()