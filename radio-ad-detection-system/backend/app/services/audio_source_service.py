import numpy as np
import librosa


TARGET_SAMPLE_RATE = 16000


def normalize_audio(
    audio: np.ndarray,
    sample_rate: int
):
    """
    Convert any incoming audio source into the
    common format used by the intelligence pipeline:

    - mono
    - 16 kHz
    - float32
    """

    audio = np.asarray(
        audio,
        dtype=np.float32
    )

    # Stereo -> mono
    if audio.ndim > 1:
        audio = np.mean(
            audio,
            axis=0
        )

    # Resample
    if sample_rate != TARGET_SAMPLE_RATE:
        audio = librosa.resample(
            audio,
            orig_sr=sample_rate,
            target_sr=TARGET_SAMPLE_RATE
        )

    # Prevent clipping
    peak = np.max(
        np.abs(audio)
    ) if len(audio) else 0

    if peak > 1.0:
        audio = audio / peak

    return audio.astype(
        np.float32
    )


def load_audio_file(file_path: str):
    """
    Adapter for prerecorded audio.

    Later other adapters can feed the same
    standardized audio pipeline.
    """

    audio, sample_rate = librosa.load(
        file_path,
        sr=None,
        mono=False
    )

    audio = normalize_audio(
        audio,
        sample_rate
    )

    return {
        "audio": audio,
        "sample_rate": TARGET_SAMPLE_RATE,
        "source_type": "file",
        "source": file_path
    }