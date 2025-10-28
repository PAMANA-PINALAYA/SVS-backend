from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from app.routers.responder_backend.config import get_db_conn
from app.routers.responder_backend.utils import insert_log
import os
from datetime import datetime

router = APIRouter()

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "patrol_photos")
os.makedirs(UPLOAD_DIR, exist_ok=True)

MIN_FINDINGS_LEN = 10
MAX_FINDINGS_LEN = 50
MIN_DESCRIPTION_LEN = 20
MAX_DESCRIPTION_LEN = 100

@router.post("/submit_patrolling")
async def submit_patrolling(
    responder_id: int = Form(...),
    area: str = Form(...),
    start_time: str = Form(...),
    finish_time: str = Form(...),
    findings: str = Form(...),
    description: str = Form(...),
    photo: UploadFile = File(None)
):
    # Validation
    findings = (findings or "").strip()
    description = (description or "").strip()

    if len(findings) < MIN_FINDINGS_LEN:
        raise HTTPException(status_code=400, 
            detail=f"Findings must be at least {MIN_FINDINGS_LEN} characters.")
    if len(findings) > MAX_FINDINGS_LEN:
        raise HTTPException(status_code=400, 
            detail=f"Findings cannot exceed {MAX_FINDINGS_LEN} characters.")
    if len(description) < MIN_DESCRIPTION_LEN:
        raise HTTPException(status_code=400, 
            detail=f"Description must be at least {MIN_DESCRIPTION_LEN} characters.")
    if len(description) > MAX_DESCRIPTION_LEN:
        raise HTTPException(status_code=400, 
            detail=f"Description cannot exceed {MAX_DESCRIPTION_LEN} characters.")

    conn = get_db_conn()
    cursor = conn.cursor()
    try:
        photo_filename = None
        if photo:
            original = os.path.basename(photo.filename)
            timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
            photo_filename = f"{timestamp}_{original}"
            photo_path = os.path.join(UPLOAD_DIR, photo_filename)
            with open(photo_path, "wb") as f:
                content = await photo.read()
                f.write(content)

        cursor.execute(
            """
            INSERT INTO patrolling (
                responder_id, area, start_time, finish_time, findings, description, photo
            ) VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (responder_id, area, start_time, finish_time, findings, description, photo_filename)
        )
        inserted = cursor.fetchone()
        conn.commit()
        patrol_id = inserted[0] if inserted else None

        try:
            insert_log(
                responder_id,
                "Patrol",
                f"Patrol in {area}: started at {start_time}, finished at {finish_time}. Findings: {findings}"
            )
        except Exception:
            pass

        return {"success": True, "message": "Patrol submitted.", "id": patrol_id}
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()