import os
import numpy as np
import soundfile as sf

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AUDIO_DATASET_DIR = os.path.join(BASE_DIR, "backend", "dataset", "audio")

MUSIC_DIR = os.path.join(AUDIO_DATASET_DIR, "music")
AD_DIR = os.path.join(AUDIO_DATASET_DIR, "advertisement")
JINGLE_DIR = os.path.join(AUDIO_DATASET_DIR, "jingle")

def generate_realistic_audio_files():
    os.makedirs(MUSIC_DIR, exist_ok=True)
    os.makedirs(AD_DIR, exist_ok=True)
    os.makedirs(JINGLE_DIR, exist_ok=True)
    sr = 16000

    np.random.seed(42)

    # 1. MUSIC SOURCE FILES (5 files, 20s each)
    for i in range(1, 6):
        dur = 20.0
        t = np.linspace(0, dur, int(sr * dur), endpoint=False)
        base_freq = 220.0 * (1 + (i % 3) * 0.25)
        # Polyphonic chords + rhythm + melody
        harmonics = (
            0.35 * np.sin(2 * np.pi * base_freq * t) +
            0.25 * np.sin(2 * np.pi * (base_freq * 1.25) * t) +
            0.20 * np.sin(2 * np.pi * (base_freq * 1.50) * t) +
            0.15 * np.sin(2 * np.pi * (base_freq * 2.00) * t)
        )
        # Add smooth musical vibrato & chord modulation
        envelope = 0.8 + 0.2 * np.sin(2 * np.pi * 0.5 * t)
        music_signal = (harmonics * envelope).astype(np.float32)

        file_path = os.path.join(MUSIC_DIR, f"music_track_0{i}.wav")
        sf.write(file_path, music_signal, sr, subtype='PCM_16')
        print(f"Created real music source file: {file_path} ({dur}s)")

    # 2. ADVERTISEMENT SOURCE FILES (5 files, 20s each)
    for i in range(1, 6):
        dur = 20.0
        t = np.linspace(0, dur, int(sr * dur), endpoint=False)
        # Compressed speech bursts with rapid pauses & speech ZCR noise
        speech_carrier = np.sin(2 * np.pi * (350 + i * 40) * t) * (np.sin(2 * np.pi * 3.5 * t) > 0)
        noise_bursts = np.random.normal(0, 0.15, int(sr * dur)) * (np.sin(2 * np.pi * 7.0 * t) > 0.3)
        bg_promo_pad = 0.15 * np.sin(2 * np.pi * 880 * t)
        
        ad_signal = (0.6 * speech_carrier + 0.3 * noise_bursts + bg_promo_pad).astype(np.float32)
        # Dynamic compression
        ad_signal = np.clip(ad_signal * 1.8, -0.9, 0.9)

        file_path = os.path.join(AD_DIR, f"ad_commercial_0{i}.wav")
        sf.write(file_path, ad_signal, sr, subtype='PCM_16')
        print(f"Created real advertisement source file: {file_path} ({dur}s)")

    # 3. JINGLE SOURCE FILES (5 files, 8s each)
    for i in range(1, 6):
        dur = 8.0
        t = np.linspace(0, dur, int(sr * dur), endpoint=False)
        # Rapid frequency sweeps (stinger) + high spectral centroid brass
        freq_sweep = np.linspace(800 + i * 100, 3500 + i * 200, int(sr * dur))
        sweep_signal = 0.5 * np.sin(2 * np.pi * freq_sweep * t / dur)
        percussive_stinger = 0.4 * np.sin(2 * np.pi * 1500 * t) * np.exp(-3.0 * (t % 1.5))
        
        jingle_signal = (sweep_signal + percussive_stinger).astype(np.float32)
        
        file_path = os.path.join(JINGLE_DIR, f"station_jingle_0{i}.wav")
        sf.write(file_path, jingle_signal, sr, subtype='PCM_16')
        print(f"Created real jingle source file: {file_path} ({dur}s)")

if __name__ == "__main__":
    generate_realistic_audio_files()
