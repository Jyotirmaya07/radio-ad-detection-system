import numpy as np
import librosa
from typing import Dict

def extract_audio_features(y: np.ndarray, sr: int = 16000) -> Dict[str, float]:
    """
    Extract key acoustic features from an audio array segment.
    Features:
    - MFCC (13 coefficients, mean & std)
    - RMS Energy (mean & std)
    - Spectral Centroid (mean & std)
    - Zero Crossing Rate (ZCR mean & std)
    - Spectral Rolloff (mean & std)
    - Energy Variance / Temporal Cues
    """
    if len(y) == 0:
        return {}

    # Ensure audio is float32 normalized
    y = y.astype(np.float32)

    # 1. RMS Energy
    rms = librosa.feature.rms(y=y)[0]
    rms_mean = float(np.mean(rms))
    rms_std = float(np.std(rms))
    rms_max = float(np.max(rms)) if len(rms) > 0 else 0.0

    # 2. Zero Crossing Rate (ZCR)
    zcr = librosa.feature.zero_crossing_rate(y=y)[0]
    zcr_mean = float(np.mean(zcr))
    zcr_std = float(np.std(zcr))

    # 3. Spectral Centroid
    spec_cent = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
    spec_cent_mean = float(np.mean(spec_cent))
    spec_cent_std = float(np.std(spec_cent))

    # 4. Spectral Rolloff
    spec_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)[0]
    rolloff_mean = float(np.mean(spec_rolloff))

    # 5. MFCCs (13 coefficients)
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
    mfcc_means = [float(np.mean(c)) for c in mfcc]
    mfcc_stds = [float(np.std(c)) for c in mfcc]

    # Combine features into a flat dictionary
    features = {
        "rms_mean": rms_mean,
        "rms_std": rms_std,
        "rms_max": rms_max,
        "zcr_mean": zcr_mean,
        "zcr_std": zcr_std,
        "spectral_centroid_mean": spec_cent_mean,
        "spectral_centroid_std": spec_cent_std,
        "spectral_rolloff_mean": rolloff_mean,
    }

    for i, (m_mean, m_std) in enumerate(zip(mfcc_means, mfcc_stds)):
        features[f"mfcc_{i+1}_mean"] = m_mean
        features[f"mfcc_{i+1}_std"] = m_std

    return features
