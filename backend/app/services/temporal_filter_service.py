from collections import deque
from typing import Dict, Optional


class TemporalConfirmationFilter:
    """
    Converts noisy per-window ML predictions into
    a stable confirmed state.

    Default policy:
    - Keep last 3 predictions
    - Prediction must meet minimum confidence
    - At least 2 matching votes required
    """

    VALID_CLASSES = {
        "Music",
        "Advertisement",
        "Jingle"
    }

    def __init__(
        self,
        history_size: int = 3,
        required_votes: int = 2,
        confidence_threshold: float = 60.0
    ):
        if required_votes > history_size:
            raise ValueError(
                "required_votes cannot exceed history_size"
            )

        self.history_size = history_size
        self.required_votes = required_votes
        self.confidence_threshold = confidence_threshold

        self.history = deque(
            maxlen=history_size
        )

        self.confirmed_class: Optional[str] = None


    def update(
        self,
        label: str,
        confidence: float
    ) -> Dict:
        """
        Add one classifier prediction and calculate
        temporal evidence.
        """

        if label not in self.VALID_CLASSES:
            raise ValueError(
                f"Unsupported class: {label}"
            )

        confidence = float(confidence)

        self.history.append({
            "label": label,
            "confidence": confidence
        })

        votes = {
            "Music": 0,
            "Advertisement": 0,
            "Jingle": 0
        }

        # Only reliable predictions participate
        # in temporal voting.
        for item in self.history:

            if (
                item["confidence"]
                >= self.confidence_threshold
            ):
                votes[item["label"]] += 1

        confirmed = None

        # Pick strongest class only when enough
        # temporal evidence exists.
        best_class = max(
            votes,
            key=votes.get
        )

        if (
            votes[best_class]
            >= self.required_votes
        ):
            confirmed = best_class

        self.confirmed_class = confirmed

        interruption_confirmed = (
            confirmed
            in {"Advertisement", "Jingle"}
        )

        music_confirmed = (
            confirmed == "Music"
        )

        return {
            "raw_prediction": label,

            "raw_confidence":
                round(confidence, 1),

            "history_count":
                len(self.history),

            "history_size":
                self.history_size,

            "required_votes":
                self.required_votes,

            "confidence_threshold":
                self.confidence_threshold,

            "votes":
                votes,

            "confirmed_class":
                confirmed,

            "music_confirmed":
                music_confirmed,

            "interruption_confirmed":
                interruption_confirmed
        }


    def reset(self):
        """
        Clear all temporal evidence.
        """

        self.history.clear()
        self.confirmed_class = None


    def get_state(self) -> Dict:
        """
        Return current filter state without
        adding a prediction.
        """

        return {
            "history":
                list(self.history),

            "confirmed_class":
                self.confirmed_class,

            "history_size":
                self.history_size,

            "required_votes":
                self.required_votes,

            "confidence_threshold":
                self.confidence_threshold
        }