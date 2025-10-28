import psycopg2
from fastapi import HTTPException
from app.routers.responder_backend.config import get_db_conn

def get_system_status():
    conn = get_db_conn()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT status FROM system_status ORDER BY id DESC LIMIT 1")
        row = cursor.fetchone()
        if row:
            return row[0]
        return "Working"
    finally:
        cursor.close()
        conn.close()

def save_system_status(status: str, superadmin_id: int, superadmin_name: str):
    if status not in ["Working", "Under Maintenance", "Shutdown"]:
        raise ValueError("Invalid status value")
    conn = get_db_conn()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO system_status (status, superadmin_id, superadmin_name) VALUES (%s, %s, %s)",
            (status, superadmin_id, superadmin_name)
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()

def check_system_status():
    status = get_system_status()
    if status in ["Shutdown", "Under Maintenance"]:
        raise HTTPException(
            status_code=503,
            detail=f"System is currently {status}. Please try again later."
        )