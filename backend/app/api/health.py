from fastapi import APIRouter

router = APIRouter()

@router.get("/health")
def health_check():
    """
    Health check endpoint returning system operational status.
    """
    return {"status": "running"}
