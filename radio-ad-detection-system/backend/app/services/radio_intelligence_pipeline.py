from typing import Dict, List
import numpy as np

from app.services import (
    audio_source_service,
    classifier_service
)

from app.services.stream_buffer_service import (
    StreamingWindowBuffer
)


class RadioIntelligencePipeline:
    """
    Continuous radio-audio classification pipeline.

    Incoming Audio
        ->
    16 kHz Mono Normalization
        ->
    Streaming Buffer
        ->
    2 sec Window / 1 sec Stride
        ->
    Feature Extraction
        ->
    Random Forest Prediction

    IMPORTANT:
    Temporal confirmation and switching decisions
    are intentionally handled by SwitchingController.
    """

    def __init__(
        self,
        source_id: str = "Station_A",
        sample_rate: int = 16000,
        window_seconds: float = 2.0,
        stride_seconds: float = 1.0,
        review_threshold: float = 70.0
    ):
        self.source_id = source_id
        self.sample_rate = sample_rate
        self.review_threshold = review_threshold

        self.buffer = StreamingWindowBuffer(
            sample_rate=sample_rate,
            window_seconds=window_seconds,
            stride_seconds=stride_seconds
        )

        self.total_windows_processed = 0


    def process_audio_chunk(
        self,
        audio: np.ndarray,
        input_sample_rate: int
    ) -> Dict:

        # 1. Standardize incoming audio
        normalized_audio = (
            audio_source_service.normalize_audio(
                audio,
                input_sample_rate
            )
        )

        # 2. Feed continuous stream buffer
        self.buffer.append(
            normalized_audio
        )

        results: List[Dict] = []

        # 3. Process every complete window
        while self.buffer.has_window():

            window = self.buffer.next_window()

            if window is None:
                break

            # 4. Shared classifier path
            prediction = (
                classifier_service.classify_audio_window(
                    audio=window["audio"],
                    sr=self.sample_rate,
                    confidence_threshold=
                        self.review_threshold
                )
            )

            self.total_windows_processed += 1

            results.append({
                "source_id":
                    self.source_id,

                "window_index":
                    window["window_index"],

                "start_sec":
                    window["start_sec"],

                "end_sec":
                    window["end_sec"],

                "prediction":
                    prediction["prediction"],

                "confidence":
                    prediction["confidence"],

                "raw_class_key":
                    prediction["raw_class_key"],

                "probabilities":
                    prediction["probabilities"],

                "needs_review":
                    prediction["needs_review"],

                "status":
                    prediction["status"]
            })

        return {
            "source_id":
                self.source_id,

            "windows_emitted":
                len(results),

            "buffered_seconds":
                self.buffer.buffered_seconds,

            "total_windows_processed":
                self.total_windows_processed,

            "results":
                results
        }


    def get_state(self) -> Dict:

        return {
            "source_id":
                self.source_id,

            "buffered_seconds":
                self.buffer.buffered_seconds,

            "total_windows_processed":
                self.total_windows_processed
        }


    def reset(self):

        self.buffer.reset()

        self.total_windows_processed = 0