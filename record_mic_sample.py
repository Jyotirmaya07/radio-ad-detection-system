import os
import sys
import time

import numpy as np
import sounddevice as sd
import soundfile as sf


DEVICE = 1
DURATION = 15


VALID_CLASSES = {
    "Music",
    "Advertisement",
    "Jingle",
}


def main():
    if len(sys.argv) != 3:
        print(
            "Usage: py record_mic_sample.py "
            "<Music|Advertisement|Jingle> <sample_number>"
        )
        sys.exit(1)

    label = sys.argv[1]
    sample_number = sys.argv[2]

    if label not in VALID_CLASSES:
        print(
            "Invalid class. Use exactly:"
        )
        print(
            "Music / Advertisement / Jingle"
        )
        sys.exit(1)

    device_info = sd.query_devices(
        DEVICE,
        "input"
    )

    sample_rate = int(
        device_info["default_samplerate"]
    )

    output_dir = os.path.join(
        "mic_calibration",
        label
    )

    os.makedirs(
        output_dir,
        exist_ok=True
    )

    output_path = os.path.join(
        output_dir,
        f"{label.lower()}_mic_{sample_number}.wav"
    )

    print()
    print("=" * 64)
    print(
        f" MICROPHONE CALIBRATION — {label.upper()}"
    )
    print("=" * 64)

    print(
        f"Input device : {device_info['name']}"
    )

    print(
        f"Duration     : {DURATION} seconds"
    )

    print(
        f"Sample rate  : {sample_rate} Hz"
    )

    print(
        f"Output       : {output_path}"
    )

    print()
    print(
        f"Prepare ONLY {label} audio on your phone."
    )

    print()
    print("Recording starts in:")

    for second in range(
        3,
        0,
        -1
    ):
        print(
            second,
            flush=True
        )

        time.sleep(1)

    print()
    print(
        "RECORDING NOW — play the audio continuously."
    )

    audio = sd.rec(
        int(
            DURATION * sample_rate
        ),
        samplerate=sample_rate,
        channels=1,
        dtype="float32",
        device=DEVICE,
    )

    sd.wait()

    audio = audio.flatten()

    peak = float(
        np.max(
            np.abs(audio)
        )
    )

    rms = float(
        np.sqrt(
            np.mean(
                audio ** 2
            )
        )
    )

    sf.write(
        output_path,
        audio,
        sample_rate
    )

    print()
    print("Recording complete.")
    print(
        f"Peak : {peak:.6f}"
    )
    print(
        f"RMS  : {rms:.6f}"
    )

    if peak < 0.001:
        print(
            "WARNING: recording is nearly silent."
        )
    elif peak < 0.01:
        print(
            "WARNING: recording level is low."
        )
    else:
        print(
            "Audio signal captured successfully."
        )

    print()
    print(
        f"Saved: {output_path}"
    )

    print("=" * 64)


if __name__ == "__main__":
    main()  