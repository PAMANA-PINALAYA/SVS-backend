import os
import json
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from typing import List
from app.routers.responder_backend.config import get_db_conn
from app.routers.responder_backend.utils import insert_log
from datetime import datetime
import uuid

router = APIRouter()

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "uploaded_photos")
os.makedirs(UPLOAD_DIR, exist_ok=True)

MAX_TITLE = 30
MAX_DESCRIPTION = 100
MAX_PHOTOS = 10

@router.post("/submit_report")
async def submit_report(
    responder_id: int = Form(...),
    report_title: str = Form(...),
    description: str = Form(...),
    category: str = Form(...),
    status: str = Form(...),
    photos: List[UploadFile] = File(None)
):
    # basic validation
    title = (report_title or "").strip()
    desc = (description or "").strip()
    if not title:
        raise HTTPException(status_code=400, detail="Report title is required")
    if len(title) > MAX_TITLE:
        raise HTTPException(status_code=400, detail=f"Report title must be at most {MAX_TITLE} characters")
    if len(desc) > MAX_DESCRIPTION:
        raise HTTPException(status_code=400, detail=f"Description must be at most {MAX_DESCRIPTION} characters")

    if photos and len(photos) > MAX_PHOTOS:
        raise HTTPException(status_code=400, detail=f"Up to {MAX_PHOTOS} photos are allowed")

    conn = get_db_conn()
    cursor = conn.cursor()
    photo_paths = []
    try:
        # Save uploaded photos with unique filenames
        if photos:
            for up in photos[:MAX_PHOTOS]:
                ext = os.path.splitext(up.filename)[1] or ".jpg"
                safe_name = f"{responder_id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex}{ext}"
                file_location = os.path.join(UPLOAD_DIR, safe_name)
                content = await up.read()
                with open(file_location, "wb") as f:
                    f.write(content)
                # store path relative to a static mount (adjust if your static mount differs)
                photo_paths.append(f"uploaded_photos/{safe_name}")

        cursor.execute(
            "INSERT INTO responders_report (responder_id, report_title, description, category, status, photos) "
            "VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
            (responder_id, title, desc, category, status, json.dumps(photo_paths))
        )
        report_id = cursor.fetchone()[0]
        conn.commit()

        # Log and admin notification (best-effort)
        try:
            insert_log(
                responder_id,
                "Report Submit",
                f"Submitted report '{title}' at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            )
        except Exception:
            pass

        # Return created id
        return {"success": True, "id": report_id}
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            cursor.close()
        except Exception:
            pass
        try:
            conn.close()
        except Exception:
            pass