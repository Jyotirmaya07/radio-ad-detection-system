from pydantic import BaseModel, Field
from typing import Optional, List, Dict

ALLOWED_CLASSES = [
    "advertisement",
    "promotional_jingle",
    "music_song",
    "rj_speech",
    "news_programme"
]

AD_CLASSES = ["advertisement", "promotional_jingle"]
NON_AD_CLASSES = ["music_song", "rj_speech", "news_programme"]

def derive_binary_label(multiclass_label: str) -> str:
    if multiclass_label in AD_CLASSES:
        return "ad_content"
    elif multiclass_label in NON_AD_CLASSES:
        return "non_ad_content"
    return "unknown"

class UploadResponse(BaseModel):
    upload_id: str
    filename: str
    file_path: str
    duration_seconds: float
    sample_rate: int
    channels: int

class SplitRequest(BaseModel):
    upload_id: str
    clip_duration_seconds: float = Field(default=8.0, ge=3.0, le=60.0)
    overlap_seconds: float = Field(default=0.0, ge=0.0, le=10.0)
    station_name: Optional[str] = "Unknown Station"
    source_name: Optional[str] = "Radio Recording"

class ClipInfo(BaseModel):
    clip_id: str
    file_path: str
    original_upload: str
    station_name: str
    source_name: str
    start_time_seconds: float
    end_time_seconds: float
    duration_seconds: float
    sample_rate: int
    channels: int
    multiclass_label: str
    binary_label: str
    split: str
    annotation_status: str
    annotator: str
    notes: str
    created_at: str

class SplitResponse(BaseModel):
    total_clips: int
    clips: List[ClipInfo]

class LabelRequest(BaseModel):
    multiclass_label: str
    station_name: Optional[str] = None
    source_name: Optional[str] = None
    notes: Optional[str] = ""

class DatasetStatsResponse(BaseModel):
    total_uploads: int
    total_generated_clips: int
    total_labelled_clips: int
    total_unlabelled_clips: int
    count_per_class: Dict[str, int]
    duration_per_class: Dict[str, float]
