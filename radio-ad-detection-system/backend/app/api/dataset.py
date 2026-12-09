import os
import uuid
from typing import List, Optional
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status
from fastapi.responses import FileResponse
from app.schemas.dataset import (
    UploadResponse, SplitRequest, SplitResponse, LabelRequest, 
    DatasetStatsResponse, ALLOWED_CLASSES
)
from app.services import audio_service

router = APIRouter(prefix="/api/dataset", tags=["Dataset Builder"])

# Allowed upload extensions
ALLOWED_EXTENSIONS = {".wav", ".mp3", ".m4a", ".ogg"}

@router.post("/upload", response_model=UploadResponse)
async def upload_audio(
    file: UploadFile = File(...),
    station_name: Optional[str] = Form("Unknown Station"),
    source_name: Optional[str] = Form("Radio Recording")
):
    """
    1. POST /api/dataset/upload
    Accept audio file (wav, mp3, m4a, ogg), save locally to backend/dataset/uploads/
    """
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{ext}'. Allowed: {list(ALLOWED_EXTENSIONS)}"
        )

    audio_service.init_dataset_structure()

    upload_id = f"up_{uuid.uuid4().hex[:8]}"
    safe_filename = f"{upload_id}_{file.filename}"
    upload_path = os.path.join(audio_service.UPLOADS_DIR, safe_filename)

    try:
        content = await file.read()
        with open(upload_path, "wb") as f:
            f.write(content)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save audio upload: {str(e)}"
        )

    try:
        duration, sample_rate, channels = audio_service.get_audio_info(upload_path)
    except Exception as e:
        # Clean up failed file
        if os.path.exists(upload_path):
            os.remove(upload_path)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Could not read audio file properties: {str(e)}"
        )

    rel_path = os.path.relpath(upload_path, audio_service.BASE_DIR).replace("\\", "/")

    return UploadResponse(
        upload_id=upload_id,
        filename=file.filename,
        file_path=rel_path,
        duration_seconds=round(duration, 2),
        sample_rate=sample_rate,
        channels=channels
    )

@router.post("/split", response_model=SplitResponse)
def split_audio(req: SplitRequest):
    """
    2. POST /api/dataset/split
    Split uploaded audio into normalized 16kHz mono WAV clips (default 8s duration).
    """
    # Find upload file in uploads directory
    found_file = None
    original_filename = "unknown"
    for fname in os.listdir(audio_service.UPLOADS_DIR):
        if fname.startswith(req.upload_id):
            found_file = os.path.join(audio_service.UPLOADS_DIR, fname)
            original_filename = fname.split("_", 1)[1] if "_" in fname else fname
            break

    if not found_file or not os.path.exists(found_file):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Upload ID '{req.upload_id}' not found in uploads directory."
        )

    try:
        clips = audio_service.split_audio_into_clips(
            upload_id=req.upload_id,
            original_filepath=found_file,
            original_filename=original_filename,
            clip_duration_sec=req.clip_duration_seconds,
            overlap_sec=req.overlap_seconds,
            station_name=req.station_name or "Unknown Station",
            source_name=req.source_name or "Radio Recording"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Audio splitting failed: {str(e)}"
        )

    return SplitResponse(
        total_clips=len(clips),
        clips=clips
    )

@router.get("/clips")
def get_all_clips():
    """
    3. GET /api/dataset/clips
    Return all clips and their annotation status.
    """
    records = audio_service.read_all_metadata()
    return {"total": len(records), "clips": records}

@router.get("/clips/{clip_id}/audio")
def stream_clip_audio(clip_id: str):
    """
    4. GET /api/dataset/clips/{clip_id}/audio
    Stream WAV audio file for HTML5 audio player.
    """
    records = audio_service.read_all_metadata()
    target_rec = next((r for r in records if r["clip_id"] == clip_id), None)

    filepath = None
    if target_rec:
        candidate = os.path.join(audio_service.BASE_DIR, target_rec["file_path"].replace("/", os.sep))
        if os.path.exists(candidate):
            filepath = candidate

    if not filepath:
        # Search unlabelled or class folders directly
        filename = f"{clip_id}.wav"
        search_dirs = [audio_service.UNLABELLED_DIR] + [
            os.path.join(audio_service.CLIPS_DIR, c) for c in ALLOWED_CLASSES
        ]
        for sdir in search_dirs:
            cand = os.path.join(sdir, filename)
            if os.path.exists(cand):
                filepath = cand
                break

    if not filepath or not os.path.exists(filepath):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Audio file for clip '{clip_id}' not found."
        )

    return FileResponse(
        filepath,
        media_type="audio/wav",
        headers={"Content-Disposition": f"inline; filename={clip_id}.wav"}
    )

@router.post("/clips/{clip_id}/label")
def label_clip(clip_id: str, req: LabelRequest):
    """
    5. POST /api/dataset/clips/{clip_id}/label
    Validate label, move clip to class folder, compute binary label, append metadata.csv.
    """
    if req.multiclass_label not in ALLOWED_CLASSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid label '{req.multiclass_label}'. Allowed: {ALLOWED_CLASSES}"
        )

    try:
        updated = audio_service.label_clip(
            clip_id=clip_id,
            multiclass_label=req.multiclass_label,
            station_name=req.station_name,
            source_name=req.source_name,
            notes=req.notes
        )
        return {"status": "success", "clip": updated}
    except FileNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.delete("/clips/{clip_id}")
def delete_clip(clip_id: str):
    """
    6. DELETE /api/dataset/clips/{clip_id}
    Delete unwanted clip safely.
    """
    deleted = audio_service.delete_clip(clip_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Clip '{clip_id}' not found."
        )
    return {"status": "success", "message": f"Clip {clip_id} deleted successfully."}

@router.get("/stats", response_model=DatasetStatsResponse)
def get_dataset_stats():
    """
    7. GET /api/dataset/stats
    Return dataset summary metrics.
    """
    return audio_service.calculate_stats()

@router.get("/metadata/export")
def export_metadata_csv():
    """
    8. GET /api/dataset/metadata/export
    Download metadata.csv file.
    """
    audio_service.init_dataset_structure()
    if not os.path.exists(audio_service.METADATA_FILE):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="metadata.csv has not been initialized yet."
        )

    return FileResponse(
        audio_service.METADATA_FILE,
        media_type="text/csv",
        filename="metadata.csv",
        headers={"Content-Disposition": "attachment; filename=metadata.csv"}
    )

@router.post("/assign-splits")
def assign_splits():
    """
    9. POST /api/dataset/assign-splits
    Assign train (70%), validation (15%), test (15%) splits grouped by original_upload.
    """
    updated_records = audio_service.assign_dataset_splits()
    return {
        "status": "success",
        "total_records": len(updated_records),
        "message": "Splits assigned successfully (70% train, 15% val, 15% test, grouped by upload)."
    }
