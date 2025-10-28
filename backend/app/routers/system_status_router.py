from fastapi import APIRouter, HTTPException, Body
from app.utils.system_status_handler import get_system_status, save_system_status

router = APIRouter(prefix="/system", tags=["System Maintenance"])

@router.get("/status")
def check_system_status():
    """Get the current system status string."""
    status = get_system_status()
    return {"status": status}

@router.post("/set_status")
def set_system_status(
    status: str = Body(..., embed=True),
    superadmin_id: int = Body(..., embed=True),
    superadmin_name: str = Body(..., embed=True)
):
    """Set the system status (Working, Under Maintenance, Shutdown)."""
    try:
        save_system_status(status, superadmin_id, superadmin_name)
        return {"message": "System status updated successfully.", "status": status}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))