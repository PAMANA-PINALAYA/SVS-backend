import psycopg2
import os
from fastapi import APIRouter, Query

router = APIRouter()

def get_db_conn():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        dbname=os.environ.get("DB_NAME", "SmartSurveillanceSystem"),
        user=os.environ.get("DB_USER", "postgres"),
        password=os.environ.get("DB_PASS", "0910")
    )

@router.get("/get_logs")
def get_logs(
    responder_id: int = Query(None),
    role: str = Query(None),
    action_type: str = Query(None),
    name: str = Query(None)
):
    conn = get_db_conn()
    cursor = conn.cursor()
    query = """
        SELECT
            id,
            user_type,
            role,
            action_type,
            description,
            related_id,
            created_at,
            user_name,
            user_photo
        FROM admin_responder_logs
    """
    params = []
    conditions = []
    if responder_id:
        conditions.append("responder_id = %s")
        params.append(responder_id)
    if role:
        conditions.append("role = %s")
        params.append(role)
    if action_type:
        conditions.append("action_type = %s")
        params.append(action_type)
    if name:
        conditions.append("LOWER(user_name) LIKE %s")
        params.append(f"%{name.lower()}%")
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY created_at DESC LIMIT 100"
    cursor.execute(query, tuple(params))
    logs = [
        {
            "id": row[0],
            "user_type": row[1],
            "role": row[2],
            "log_type": row[3],  # frontend expects log_type
            "description": row[4],
            "related_id": row[5],
            "created_at": row[6].strftime("%Y-%m-%d %H:%M:%S"),
            "user_name": row[7],
            "user_photo": row[8]
        }
        for row in cursor.fetchall()
    ]
    cursor.close()
    conn.close()
    return {"logs": logs}