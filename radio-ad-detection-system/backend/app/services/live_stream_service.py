import shutil
import subprocess
import threading
import time
from typing import Dict, Optional

import numpy as np

from app.services.live_radio_engine import LiveRadioEngine


SAMPLE_RATE = 16000
CHUNK_SECONDS = 0.5


class FFmpegRadioStream:
    """
    Converts a continuous radio/audio stream into
    16 kHz mono float32 PCM for the ML pipeline.
    """

    def __init__(
        self,
        stream_url: str,
        sample_rate: int = SAMPLE_RATE
    ):
        self.stream_url = stream_url
        self.sample_rate = sample_rate
        self.process: Optional[subprocess.Popen] = None


    def start(self):

        if shutil.which("ffmpeg") is None:
            raise RuntimeError(
                "FFmpeg is not available in PATH."
            )

        command = [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostdin",

            "-i",
            self.stream_url,

            "-vn",
            "-ac", "1",
            "-ar", str(self.sample_rate),

            "-f",
            "f32le",

            "pipe:1",
        ]

        self.process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=0
        )


    def read_chunk(
        self,
        seconds: float = CHUNK_SECONDS
    ) -> np.ndarray:

        if (
            self.process is None
            or self.process.stdout is None
        ):
            raise RuntimeError(
                "Stream is not running."
            )

        samples = int(
            self.sample_rate * seconds
        )

        bytes_required = samples * 4

        data = bytearray()

        while len(data) < bytes_required:

            block = self.process.stdout.read(
                bytes_required - len(data)
            )

            if not block:
                raise RuntimeError(
                    "Radio stream ended or became unavailable."
                )

            data.extend(block)

        return np.frombuffer(
            bytes(data),
            dtype=np.float32
        ).copy()


    def stop(self):

        if self.process is None:
            return

        try:
            self.process.terminate()
            self.process.wait(timeout=2)

        except Exception:

            try:
                self.process.kill()
            except Exception:
                pass

        finally:
            self.process = None


class LiveStreamSession:

    def __init__(
        self,
        stations: Dict[str, Dict]
    ):

        if "Station_A" not in stations:
            raise ValueError(
                "Station_A must be the primary station."
            )

        if len(stations) < 2:
            raise ValueError(
                "At least two stations are required."
            )

        self.stations = stations

        self.engine = LiveRadioEngine(
            stations
        )

        self.streams: Dict[
            str,
            FFmpegRadioStream
        ] = {}

        self.running = False
        self.error: Optional[str] = None
        self.started_at: Optional[float] = None
        self.stopped_at: Optional[float] = None

        self.thread: Optional[
            threading.Thread
        ] = None

        self.lock = threading.Lock()

        self.last_decision = None
        self.recent_decisions = []

        self.total_decisions = 0
        self.total_switches = 0


    def start(self):

        if self.running:
            return

        self.error = None

        # Open all station streams
        for station_id, config in self.stations.items():

            stream_url = config.get(
                "stream_url"
            )

            if not stream_url:
                raise ValueError(
                    f"{station_id} has no stream_url."
                )

            stream = FFmpegRadioStream(
                stream_url
            )

            stream.start()

            self.streams[
                station_id
            ] = stream

        self.running = True
        self.started_at = time.time()
        self.stopped_at = None

        self.thread = threading.Thread(
            target=self._run,
            daemon=True
        )

        self.thread.start()


    def _run(self):

        sample_rates = {
            station_id: SAMPLE_RATE
            for station_id in self.stations
        }

        try:

            while self.running:

                chunks = {}

                # Read 0.5 sec from every station
                for station_id in self.stations:

                    chunks[
                        station_id
                    ] = (
                        self.streams[
                            station_id
                        ].read_chunk(
                            CHUNK_SECONDS
                        )
                    )

                output = (
                    self.engine
                    .process_synchronized_chunks(
                        audio_chunks=chunks,
                        sample_rates=sample_rates
                    )
                )

                decisions = output.get(
                    "decisions",
                    []
                )

                if not decisions:
                    continue

                with self.lock:

                    for decision in decisions:

                        self.total_decisions += 1

                        self.last_decision = decision

                        if decision.get(
                            "switch_executed"
                        ):
                            self.total_switches += 1

                        self.recent_decisions.append(
                            decision
                        )

                    # Keep only latest 30 decisions
                    self.recent_decisions = (
                        self.recent_decisions[
                            -30:
                        ]
                    )

        except Exception as exc:

            with self.lock:
                self.error = str(exc)

        finally:

            self.running = False

            for stream in self.streams.values():
                stream.stop()


    def stop(self):
        if self.running:
         self.stopped_at = time.time()

        self.running = False

        for stream in self.streams.values():
            stream.stop()


    def status(self):

        with self.lock:

            tuner_state = (
                self.engine
                .tuner
                .get_state()
            )

            return {
                "running":
                    self.running,

                "error":
                    self.error,

                "uptime_seconds":
                     round(
                     (
                       time.time()
                       if self.running
                       else (
                         self.stopped_at
                         or time.time()
                        )
                     )
                    - self.started_at,
                    1
                )
                    if self.started_at
                    else 0.0,

                "active_station":
                    self.engine
                    .controller
                    .active_station_id,

                "tuner_state":
                    tuner_state,

                "total_decisions":
                    self.total_decisions,

                "total_switches":
                    self.total_switches,

                "last_decision":
                    self.last_decision,

                "recent_decisions":
                    list(
                        self.recent_decisions
                    ),
            }


class LiveStreamManager:

    def __init__(self):

        self.session: Optional[
            LiveStreamSession
        ] = None

        self.lock = threading.Lock()


    def start(
        self,
        stations: Dict[str, Dict]
    ):

        with self.lock:

            if (
                self.session
                and self.session.running
            ):
                raise RuntimeError(
                    "Live radio session is already running."
                )

            self.session = LiveStreamSession(
                stations
            )

            self.session.start()

            return self.session.status()


    def stop(self):

        with self.lock:

            if self.session is None:
                return {
                    "running": False
                }

            self.session.stop()

            return self.session.status()


    def status(self):

        with self.lock:

            if self.session is None:

                return {
                    "running": False,
                    "error": None,
                    "active_station":
                        "Station_A",
                    "total_decisions": 0,
                    "total_switches": 0,
                    "last_decision": None,
                    "recent_decisions": [],
                }

            return self.session.status()


live_stream_manager = LiveStreamManager()