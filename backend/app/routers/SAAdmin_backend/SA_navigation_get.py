from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from typing import Optional
import psycopg2
import os

router = APIRouter()

# Adjust these to your actual DB credentials
DB_HOST = "localhost"
DB_PORT = 5432
DB_NAME = "SmartSurveillanceSystem"
DB_USER = "postgres"
DB_PASS = "0910"

@router.get("/superadmin/profile/{superadmin_id}")
def get_superadmin_profile(superadmin_id: int):
    try:
        conn = psycopg2.connect(
            host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASS
        )
        cur = conn.cursor()
        cur.execute(
            "SELECT id, full_name, photo, email FROM superadmin_users WHERE id = %s", (superadmin_id,)
        )
        row = cur.fetchone()
        cur.close()
        conn.close()
        if not row:
            raise HTTPException(status_code=404, detail="Superadmin not found")
        return {
            "id": row[0],
            "full_name": row[1],
            "photo": row[2],
            "email": row[3]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Optional: Serve profile pictures (if not already served by StaticFiles)
@router.get("/static/SAProfilepicture/{filename}")
def get_profile_picture(filename: str):
    folder = os.path.join(os.path.dirname(__file__), "../../../SAProfilepicture")
    file_path = os.path.abspath(os.path.join(folder, filename))
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(file_path)