# Real-Time Radio Advertisement Detection and Intelligent Frequency Switching System

A Final Year Project for Intelligent Detection of Radio Advertisements and Automatic Frequency Switching.

---

## 📌 Project Overview

This project develops an automated system to improve the radio listening experience. When a listener tunes to a primary radio station, the system continuously monitors the broadcast audio stream. When an advertisement, commercial jingle, or promotional segment is detected, the system automatically evaluates available alternative stations, selects the best ad-free alternative, and switches playback. The system continues to monitor the original station in the background and automatically returns to it once the commercial break ends.

---

## 🎯 Problem Statement & Objectives

### Problem Statement
Broadcast radio stations rely heavily on commercial advertising breaks that disrupt continuous audio listening. Existing manual channel switching is tedious and often results in listeners missing the resumption of the main radio program.

### Objectives
1. **Multi-Station Monitoring**: Monitor a primary station while keeping alternative channels accessible.
2. **Advertisement and Jingle Detection**: Differentiate advertising segments and promotional jingles from normal songs, RJ speech, and news.
3. **Automatic Frequency Switching**: Dynamically switch playback to an ad-free station.
4. **Background Monitoring & Return**: Silently monitor the primary station and return automatically when the advertisement ends.
5. **Dataset Collection & Engineering**: Build a structured, annotated audio dataset for model development.

---

## 🔄 System Workflow

```
Primary Radio Station
        ↓
Audio Continuous Monitoring
        ↓
Advertisement / Jingle Detected
        ↓
Evaluate Alternative Radio Stations
        ↓
Select Best Alternative Station
        ↓
Switch Playback
        ↓
Monitor Original Station in Background
        ↓
Advertisement Ends
        ↓
Automatic Return to Original Station
```

---

## 🛠️ Dataset Engineering & Processing

- **Input Audio Format**: WAV recordings (10-minute captures, 44.1 kHz, Stereo).
- **Clip Processing**: Segmented into 8-second clips, normalized to **16 kHz, Mono, 16-bit PCM WAV**.
- **Multiclass Categories**:
  1. `advertisement` (Spoken commercial ads)
  2. `promotional_jingle` (Musical or sung branded promos)
  3. `music_song` (Standard songs)
  4. `rj_speech` (Radio Jockey talk, conversations)
  5. `news_programme` (News bulletins, traffic updates)
- **Binary Mapping**:
  - `advertisement` + `promotional_jingle` = `ad_content`
  - `music_song` + `rj_speech` + `news_programme` = `non_ad_content`
- **Data Leakage Prevention**: Split assignments (70% Train, 15% Validation, 15% Test) are grouped strictly by `original_upload`.

---

## 📂 Project Structure

```
radio-ad-detection-system/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── health.py
│   │   │   └── dataset.py
│   │   ├── services/
│   │   │   └── audio_service.py
│   │   ├── schemas/
│   │   │   └── dataset.py
│   │   └── main.py
│   └── dataset/
│       ├── uploads/
│       ├── clips/
│       └── metadata.csv
└── frontend/
    ├── src/
    │   ├── components/
    │   │   ├── Navbar.jsx
    │   │   └── Footer.jsx
    │   ├── pages/
    │   │   ├── LandingPage.jsx
    │   │   ├── DashboardPage.jsx
    │   │   ├── DatasetBuilderPage.jsx
    │   │   ├── ArchitecturePage.jsx
    │   │   ├── DocumentationPage.jsx
    │   │   └── AboutPage.jsx
    │   └── App.jsx
    ├── index.html
    └── package.json
```

---

## ⚡ Setup & Execution

### 1. Run Backend (FastAPI)
```bash
cd backend
python -m uvicorn app.main:app --reload --port 8000
```
- API Base: `http://localhost:8000`
- Health Route: `http://localhost:8000/health`

### 2. Run Frontend (React + Vite)
```bash
cd frontend
npm.cmd run dev
```
- Local Web App: `http://localhost:5173`

---

## 📄 License
Academic Project Repository. All rights reserved.
