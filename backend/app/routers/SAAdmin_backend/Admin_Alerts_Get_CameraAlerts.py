from fastapi import APIRouter, HTTPException
from app.routers.SAAdmin_backend.Admin_Notification_get import add_admin_notification
import psycopg2
import os
from app.utils.system_status_handler import check_system_status


router = APIRouter()

DETECTED_FOOTAGES_DIR = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__), "..", "..", "..", "Detected_Footages"
    )
)

@router.get("/admin/camera_alerts")
def get_camera_alerts():
    conn = psycopg2.connect(
        host="localhost",
        dbname="SmartSurveillanceSystem",
        user="postgres",
        password="0910"
    )
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT id, camera_name, alert_type, description, timestamp, city, barangay, street, exact_location, brand, model, risk_level, is_read, from_latitude, from_longitude, photo
            FROM camera_alerts
            ORDER BY timestamp DESC
        """)
        alerts = []
        for row in cursor.fetchall():
            photo_filename = row[15]
            photo_path = os.path.join(DETECTED_FOOTAGES_DIR, photo_filename) if photo_filename else None
            photo_exists = photo_path and os.path.exists(photo_path)
            alerts.append({
                "id": row[0],
                "camera_name": row[1],
                "alert_type": row[2],
                "description": row[3],
                "timestamp": str(row[4]),
                "city": row[5],
                "barangay": row[6],
                "street": row[7],
                "exact_location": row[8],
                "brand": row[9],
                "model": row[10],
                "risk_level": row[11],
                "is_read": row[12],
                "latitude": row[13],
                "longitude": row[14],
                "photo": photo_filename,
                "photo_exists": bool(photo_exists)
            })
        return alerts
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()

@router.get("/admin/gallery/images")
def get_gallery_images():
    if not os.path.exists(DETECTED_FOOTAGES_DIR):
        return []
    images = [f for f in os.listdir(DETECTED_FOOTAGES_DIR) if f.lower().endswith((".jpg", ".jpeg", ".png"))]
    images.sort(reverse=True)
    return images

@router.get("/admin/gallery/alert_by_photo")
def get_alert_by_photo(photo_filename: str):
    conn = psycopg2.connect(
        host="localhost",
        dbname="SmartSurveillanceSystem",
        user="postgres",
        password="0910"
    )
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT camera_name, alert_type, description, risk_level, timestamp, city, barangay, street, exact_location, brand, model, from_latitude, from_longitude, photo FROM camera_alerts WHERE photo = %s ORDER BY timestamp DESC LIMIT 1",
            (photo_filename,)
        )
        row = cursor.fetchone()
        if not row:
            return None
        return {
            "camera_name": row[0],
            "alert_type": row[1],
            "description": row[2],
            "risk_level": row[3],
            "timestamp": str(row[4]),
            "city": row[5],
            "barangay": row[6],
            "street": row[7],
            "exact_location": row[8],
            "brand": row[9],
            "model": row[10],
            "from_latitude": row[11],
            "from_longitude": row[12],
            "photo": row[13]
        }
    finally:
        cursor.close()
        conn.close()

@router.post("/admin/mark_alert_read")
def mark_alert_as_read(alert_id: int):
    conn = psycopg2.connect(
        host="localhost",
        dbname="SmartSurveillanceSystem",
        user="postgres",
        password="0910"
    )
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE camera_alerts SET is_read = TRUE WHERE id = %s", (alert_id,))
        conn.commit()
        return {"success": True}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()