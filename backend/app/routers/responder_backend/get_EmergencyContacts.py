from fastapi import APIRouter, HTTPException
from app.utils.system_status_handler import get_system_status
from app.routers.responder_backend.config import get_db_conn

router = APIRouter()

@router.get("/get_emergencycontacts")
def get_emergencycontacts():
    status = get_system_status()
    if status != "Working":
        raise HTTPException(status_code=401, detail="System is not available")
    conn = get_db_conn()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, name, phone, role, address, is_active, created_by, created_at, updated_at
        FROM emergency_contacts
        WHERE is_active = TRUE
        ORDER BY name ASC
    """)
    contacts = cursor.fetchall()
    contact_list = [
        {
            "id": row[0],
            "name": row[1],
            "phone": row[2],
            "role": row[3],
            "address": row[4],
            "is_active": row[5],
            "created_by": row[6],
            "created_at": str(row[7]),
            "updated_at": str(row[8])
        }
        for row in contacts
    ]
    cursor.close()
    conn.close()
    return {"contacts": contact_list}