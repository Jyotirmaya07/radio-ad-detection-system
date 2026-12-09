import os
import numpy as np
import soundfile as sf

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOADS_DIR = os.path.join(BASE_DIR, "backend", "dataset", "uploads")

def generate_station_stream_files():
    os.makedirs(UPLOADS_DIR, exist_ok=True)
    sr = 16000

    # 1. Mirchi 98.3: 0-12s Music, 12-24s Advertisement
    dur = 24.0
    t = np.linspace(0, dur, int(sr * dur), endpoint=False)
    music_part = 0.4 * np.sin(2 * np.pi * 440 * t[:sr*12]) + 0.2 * np.sin(2 * np.pi * 880 * t[:sr*12])
    ad_part = 0.8 * np.sin(2 * np.pi * 1200 * t[sr*12:]) + 0.3 * np.random.normal(0, 0.15, sr*12)
    mirchi_wave = np.concatenate([music_part, ad_part]).astype(np.float32)
    sf.write(os.path.join(UPLOADS_DIR, "mirchi_983_stream.wav"), mirchi_wave, sr, subtype='PCM_16')

    # 2. Red FM 93.5: 0-24s Continuous Music
    music_wave = (0.4 * np.sin(2 * np.pi * 330 * t) + 0.2 * np.sin(2 * np.pi * 660 * t)).astype(np.float32)
    sf.write(os.path.join(UPLOADS_DIR, "red_935_stream.wav"), music_wave, sr, subtype='PCM_16')

    # 3. Fever FM 104: 0-16s Continuous Jingle
    dur_j = 16.0
    t_j = np.linspace(0, dur_j, int(sr * dur_j), endpoint=False)
    freq_sweep = np.linspace(900, 3200, int(sr * dur_j))
    jingle_wave = (0.5 * np.sin(2 * np.pi * freq_sweep * t_j / dur_j) + 0.3 * np.sin(2 * np.pi * 1400 * t_j)).astype(np.float32)
    sf.write(os.path.join(UPLOADS_DIR, "fever_104_stream.wav"), jingle_wave, sr, subtype='PCM_16')

    # 4. Radio City 91.1: 0-24s Continuous Music
    music_wave2 = (0.4 * np.sin(2 * np.pi * 523 * t) + 0.2 * np.sin(2 * np.pi * 1046 * t)).astype(np.float32)
    sf.write(os.path.join(UPLOADS_DIR, "city_911_stream.wav"), music_wave2, sr, subtype='PCM_16')

    print("Generated prerecorded multi-station stream files in backend/dataset/uploads/")

if __name__ == "__main__":
    generate_station_stream_files()
