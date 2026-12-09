from abc import ABC, abstractmethod
from typing import Dict, List, Optional


class TunerInterface(ABC):
    """
    Hardware-independent tuner contract.

    Current prototype:
        SoftwareTuner

    Future deployment:
        SDRTuner / VehicleFMTuner
    """

    @abstractmethod
    def tune(
        self,
        station_id: str,
        timestamp_sec: Optional[float] = None
    ) -> Dict:
        pass

    @abstractmethod
    def get_state(self) -> Dict:
        pass


class SoftwareTuner(TunerInterface):
    """
    Simulates radio-frequency switching in software.

    It does NOT control physical RF hardware.
    It represents the tuner layer used by the
    current laptop prototype.
    """

    def __init__(
        self,
        stations: Dict[str, Dict],
        initial_station: str = "Station_A"
    ):
        if initial_station not in stations:
            raise ValueError(
                f"Unknown initial station: "
                f"{initial_station}"
            )

        self.stations = stations

        self.active_station_id = (
            initial_station
        )

        self.switch_history: List[Dict] = []


    def tune(
        self,
        station_id: str,
        timestamp_sec: Optional[float] = None
    ) -> Dict:

        if station_id not in self.stations:
            raise ValueError(
                f"Unknown station: {station_id}"
            )

        previous_station = (
            self.active_station_id
        )

        # No unnecessary operation
        if station_id == previous_station:

            return {
                "changed": False,
                "from": previous_station,
                "to": station_id,
                "timestamp_sec":
                    timestamp_sec
            }

        self.active_station_id = (
            station_id
        )

        event = {
            "changed": True,

            "from":
                previous_station,

            "to":
                station_id,

            "timestamp_sec":
                timestamp_sec,

            "frequency":
                self.stations[
                    station_id
                ].get(
                    "frequency"
                ),

            "station_name":
                self.stations[
                    station_id
                ].get(
                    "name",
                    station_id
                )
        }

        self.switch_history.append(
            event
        )

        return event


    def get_state(self) -> Dict:

        station = self.stations[
            self.active_station_id
        ]

        return {
            "active_station_id":
                self.active_station_id,

            "station_name":
                station.get(
                    "name",
                    self.active_station_id
                ),

            "frequency":
                station.get(
                    "frequency"
                ),

            "total_hardware_commands":
                len(
                    self.switch_history
                ),

            "switch_history":
                list(
                    self.switch_history
                )
        }


    def reset(self):

        self.active_station_id = (
            "Station_A"
        )

        self.switch_history = []