from fastapi import APIRouter, HTTPException
from app.routers.responder_backend.config import get_db_conn
import psycopg2.extras
import os

router = APIRouter()

BASE_URL = os.environ.get("BASE_URL", "http://10.90.217.246:8000")
PHOTO_STATIC_PREFIX = "/static/patrol_photos/"

@router.get("/get_patrolling/{responder_id}")
def get_patrolling(responder_id: int):
    conn = None
    cursor = None
    try:
        conn = get_db_conn()
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cursor.execute("""
            SELECT id, responder_id, area, start_time, finish_time, findings, description, photo
            FROM patrolling
            WHERE responder_id = %s
            ORDER BY id DESC
        """, (responder_id,))
        rows = cursor.fetchall() or []

        results = []
        for r in rows:
            start_time = r.get("start_time")
            finish_time = r.get("finish_time")
            photo_filename = r.get("photo")
            photo_url = None
            if photo_filename:
                # build absolute url to the static file route
                photo_url = f"{BASE_URL}{PHOTO_STATIC_PREFIX}{photo_filename}"
            results.append({
                "id": r.get("id"),
                "responder_id": r.get("responder_id"),
                "area": r.get("area") or "",
                "start_time": start_time.isoformat() if start_time is not None else None,
                "finish_time": finish_time.isoformat() if finish_time is not None else None,
                "findings": r.get("findings") or "",
                "description": r.get("description") or "",
                "photo": photo_filename,     # filename or None
                "photo_url": photo_url       # absolute url or None
            })
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()