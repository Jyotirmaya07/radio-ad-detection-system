from collections import deque
import numpy as np


class StreamingWindowBuffer:
    """
    Efficient continuous-audio buffer.

    Default behaviour:
    - Sample rate: 16 kHz
    - Window: 2 seconds
    - Stride: 1 second

    Incoming audio may arrive in chunks of any size.
    The buffer emits overlapping classifier windows.
    """

    def __init__(
        self,
        sample_rate: int = 16000,
        window_seconds: float = 2.0,
        stride_seconds: float = 1.0
    ):
        self.sample_rate = sample_rate

        self.window_seconds = window_seconds
        self.stride_seconds = stride_seconds

        self.window_samples = int(
            sample_rate * window_seconds
        )

        self.stride_samples = int(
            sample_rate * stride_seconds
        )

        self._chunks = deque()

        self._buffered_samples = 0

        # Number of samples already advanced through
        # the continuous stream.
        self._stream_position_samples = 0

        self._window_index = 0


    def append(self, audio):
        """
        Add normalized mono audio samples.

        Expected:
        float32 mono PCM, ideally 16 kHz.
        """

        if audio is None:
            return

        samples = np.asarray(
            audio,
            dtype=np.float32
        ).flatten()

        if samples.size == 0:
            return

        self._chunks.append(samples)

        self._buffered_samples += samples.size


    def has_window(self) -> bool:
        """
        True when at least one complete classifier
        window is available.
        """

        return (
            self._buffered_samples
            >= self.window_samples
        )


    def _peek_samples(self, count: int):
        """
        Read the first N samples without removing them.
        """

        parts = []

        remaining = count

        for chunk in self._chunks:

            if remaining <= 0:
                break

            take = min(
                remaining,
                len(chunk)
            )

            parts.append(
                chunk[:take]
            )

            remaining -= take

        if remaining > 0:
            return None

        return np.concatenate(parts).astype(
            np.float32,
            copy=False
        )


    def _drop_samples(self, count: int):
        """
        Remove N samples from the front of the buffer.
        """

        remaining = count

        while (
            remaining > 0
            and self._chunks
        ):

            first = self._chunks[0]

            if len(first) <= remaining:

                removed = len(first)

                self._chunks.popleft()

                remaining -= removed

                self._buffered_samples -= removed

            else:

                self._chunks[0] = first[
                    remaining:
                ]

                self._buffered_samples -= remaining

                remaining = 0


    def next_window(self):
        """
        Return the next overlapping audio window.

        Returns None if insufficient audio exists.
        """

        if not self.has_window():
            return None

        samples = self._peek_samples(
            self.window_samples
        )

        if samples is None:
            return None

        start_sample = (
            self._stream_position_samples
        )

        end_sample = (
            start_sample
            + self.window_samples
        )

        result = {
            "window_index":
                self._window_index,

            "audio":
                samples,

            "start_sec":
                round(
                    start_sample
                    / self.sample_rate,
                    3
                ),

            "end_sec":
                round(
                    end_sample
                    / self.sample_rate,
                    3
                ),

            "duration_sec":
                self.window_seconds,

            "sample_rate":
                self.sample_rate
        }

        # Advance only by stride.
        # This creates overlapping windows.
        self._drop_samples(
            self.stride_samples
        )

        self._stream_position_samples += (
            self.stride_samples
        )

        self._window_index += 1

        return result


    def get_available_windows(self):
        """
        Return all currently available windows.
        """

        windows = []

        while self.has_window():

            window = self.next_window()

            if window is None:
                break

            windows.append(window)

        return windows


    @property
    def buffered_seconds(self):
        return round(
            self._buffered_samples
            / self.sample_rate,
            3
        )


    def reset(self):
        """
        Clear the stream and restart timing.
        """

        self._chunks.clear()

        self._buffered_samples = 0

        self._stream_position_samples = 0

        self._window_index = 0