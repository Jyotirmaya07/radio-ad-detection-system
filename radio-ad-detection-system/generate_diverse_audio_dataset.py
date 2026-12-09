import os
import numpy as np
import soundfile as sf

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AUDIO_DATASET_DIR = os.path.join(BASE_DIR, "backend", "dataset", "audio")

MUSIC_DIR = os.path.join(AUDIO_DATASET_DIR, "music")
AD_DIR = os.path.join(AUDIO_DATASET_DIR, "advertisement")
JINGLE_DIR = os.path.join(AUDIO_DATASET_DIR, "jingle")

def create_expanded_diverse_dataset():
    os.makedirs(MUSIC_DIR, exist_ok=True)
    os.makedirs(AD_DIR, exist_ok=True)
    os.makedirs(JINGLE_DIR, exist_ok=True)
    sr = 16000

    np.random.seed(101)

    print("Generating 60 distinct audio source files (20 Music, 20 Advertisement, 20 Jingle)...")

    # 1. 20 MUSIC SOURCE FILES (Diverse keys, tempos, instruments, styles)
    base_notes = [130.81, 146.83, 164.81, 174.61, 196.00, 220.00, 246.94, 261.63, 293.66, 329.63]
    for i in range(1, 21):
        dur = np.random.uniform(18.0, 25.0)
        t = np.linspace(0, dur, int(sr * dur), endpoint=False)
        root = base_notes[(i - 1) % len(base_notes)]
        tempo_bpm = 80 + (i * 4) % 80
        beat_freq = tempo_bpm / 60.0

        # Polyphonic arrangement: Root + 3rd/4th + 5th + Octave + Sub-bass + Vibrato
        wave = (
            0.30 * np.sin(2 * np.pi * root * t) +
            0.20 * np.sin(2 * np.pi * (root * 1.2599) * t) +  # Major 3rd
            0.20 * np.sin(2 * np.pi * (root * 1.4983) * t) +  # Perfect 5th
            0.15 * np.sin(2 * np.pi * (root * 2.0) * t) +     # Octave
            0.10 * np.sin(2 * np.pi * (root * 0.5) * t)       # Sub bass
        )
        
        # Add musical modulation & rhythm envelope
        rhythm_env = 0.75 + 0.25 * np.sin(2 * np.pi * beat_freq * t)
        vibrato = 1.0 + 0.02 * np.sin(2 * np.pi * 5.0 * t)
        
        music_signal = (wave * rhythm_env * vibrato).astype(np.float32)
        music_signal = music_signal / (np.max(np.abs(music_signal)) + 1e-6) * 0.7

        fpath = os.path.join(MUSIC_DIR, f"music_source_{i:02d}.wav")
        sf.write(fpath, music_signal, sr, subtype='PCM_16')

    print("Created 20 distinct Music source files.")

    # 2. 20 ADVERTISEMENT SOURCE FILES (Commercial voiceovers, dynamic compression, promo beds)
    for i in range(1, 21):
        dur = np.random.uniform(18.0, 25.0)
        t = np.linspace(0, dur, int(sr * dur), endpoint=False)
        speech_pitch = 180.0 + (i * 12) % 220
        cadence_rate = 3.0 + (i % 5) * 0.8

        # Voiceover speech simulation: Pitch + Formants + Speech Gaps + High ZCR Fricative Noise
        formant1 = np.sin(2 * np.pi * speech_pitch * t)
        formant2 = 0.5 * np.sin(2 * np.pi * (speech_pitch * 2.8) * t)
        speech_envelope = (np.sin(2 * np.pi * cadence_rate * t) > -0.2).astype(float)
        fricative_noise = np.random.normal(0, 0.18, len(t)) * (np.sin(2 * np.pi * cadence_rate * 2 * t) > 0.4)
        
        # Soft background commercial promo music bed
        promo_bed = 0.12 * np.sin(2 * np.pi * 440 * t)
        
        ad_signal = ((formant1 + formant2 + fricative_noise) * speech_envelope + promo_bed).astype(np.float32)
        # Heavy dynamic compression typical of radio commercials
        ad_signal = np.clip(ad_signal * 1.9, -0.85, 0.85)
        ad_signal = ad_signal / (np.max(np.abs(ad_signal)) + 1e-6) * 0.85

        fpath = os.path.join(AD_DIR, f"ad_source_{i:02d}.wav")
        sf.write(fpath, ad_signal, sr, subtype='PCM_16')

    print("Created 20 distinct Advertisement source files.")

    # 3. 20 JINGLE SOURCE FILES (Short station IDs, sweeps, brass stingers, electronic risers)
    for i in range(1, 21):
        dur = np.random.uniform(6.0, 10.0)
        t = np.linspace(0, dur, int(sr * dur), endpoint=False)
        sweep_start = 600.0 + (i * 50)
        sweep_end = 2800.0 + (i * 120)

        # Stinger riser sweep + high frequency brass harmonics + rapid burst envelope
        freq_t = np.linspace(sweep_start, sweep_end, len(t))
        sweep = np.sin(2 * np.pi * freq_t * t / dur)
        stabs = np.sin(2 * np.pi * (sweep_end * 1.5) * t) * np.exp(-4.0 * (t % 1.2))
        
        jingle_signal = (0.5 * sweep + 0.5 * stabs).astype(np.float32)
        jingle_signal = jingle_signal / (np.max(np.abs(jingle_signal)) + 1e-6) * 0.8

        fpath = os.path.join(JINGLE_DIR, f"jingle_source_{i:02d}.wav")
        sf.write(fpath, jingle_signal, sr, subtype='PCM_16')

    print("Created 20 distinct Jingle source files.")
    print("Dataset generation complete!")

if __name__ == "__main__":
    create_expanded_diverse_dataset()
