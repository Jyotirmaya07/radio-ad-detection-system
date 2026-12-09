import sounddevice as sd
import soundfile as sf
import numpy as np

DEVICE = 1
DURATION = 10

info = sd.query_devices(
    DEVICE,
    "input"
)

SAMPLE_RATE = int(
    info["default_samplerate"]
)

print("=" * 60)
print(" MICROPHONE SIGNAL TEST")
print("=" * 60)

print("Using device:")
print(info["name"])

print("Sample rate:")
print(SAMPLE_RATE)

print()
print("NOW SPEAK OR PLAY PHONE AUDIO NEAR THE LAPTOP")
print("Recording for 10 seconds...")
print()

audio = sd.rec(
    int(DURATION * SAMPLE_RATE),
    samplerate=SAMPLE_RATE,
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

print("Peak:", peak)
print("RMS :", rms)

sf.write(
    "microphone_test.wav",
    audio,
    SAMPLE_RATE
)

print()
print(
    "Saved microphone_test.wav"
)

if peak < 0.001:
    print(
        "RESULT: MIC SIGNAL IS NEAR SILENT"
    )

elif peak < 0.01:
    print(
        "RESULT: MIC SIGNAL IS VERY LOW"
    )

else:
    print(
        "RESULT: MICROPHONE IS WORKING"
    )

print("=" * 60)