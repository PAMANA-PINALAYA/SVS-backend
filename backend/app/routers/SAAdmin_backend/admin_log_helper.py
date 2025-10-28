from fastapi import APIRouter, HTTPException, Query
import psycopg2
import os

router = APIRouter()

def get_db_conn():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        dbname=os.environ.get("DB_NAME", "SmartSurveillanceSystem"),
        user=os.environ.get("DB_USER", "postgres"),
        password=os.environ.get("DB_PASS", "0910")
    )

@router.post("/admin/log_action")
def log_action(
    admin_id: int = None,
    responder_id: int = None,
    user_type: str = None,
    role: str = None,
    action_type: str = None,
    description: str = None,
    related_id: int = None,
    user_name: str = None,
    user_photo: str = None
):
    if not user_type:
        user_type = "admin" if admin_id else "responder"
    if not role:
        role = "Admin" if admin_id else "Responder"
    if not user_name:
        if admin_id:
            user_name = get_admin_name(admin_id)
        elif responder_id:
            user_name = get_responder_name(responder_id)
        else:
            user_name = "Unknown"
    if not user_photo:
        user_photo = "profile.png"
    conn = get_db_conn()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO admin_responder_logs (
                admin_id, responder_id, user_type, role, action_type, description, related_id, user_name, user_photo
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (admin_id, responder_id, user_type, role, action_type, description, related_id, user_name, user_photo))
        conn.commit()
        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()

@router.get("/admin/get_admin_name")
def get_admin_name(admin_id: int):
    conn = get_db_conn()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT full_name FROM admin_users WHERE id = %s", (admin_id,))
        row = cursor.fetchone()
        return row[0] if row else "Unknown Admin"
    finally:
        cursor.close()
        conn.close()

@router.get("/admin/get_responder_name")
def get_responder_name(responder_id: int):
    conn = get_db_conn()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT full_name FROM responders WHERE id = %s", (responder_id,))
        row = cursor.fetchone()
        return row[0] if row else "Unknown Responder"
    finally:
        cursor.close()
        conn.close()

@router.post("/admin/mark_alert_as_read")
def mark_alert_as_read(alert_id: int):
    conn = get_db_conn()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE camera_alerts SET is_read = TRUE WHERE id = %s", (alert_id,))
        conn.commit()
        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()

@router.get("/admin/logs")
def get_logs(
    admin_id: int = Query(None),
    responder_id: int = Query(None),
    user_type: str = Query(None),
    role: str = Query(None),
    action_type: str = Query(None),
    name: str = Query(None),
    limit: int = Query(100)
):
    conn = get_db_conn()
    cursor = conn.cursor()
    query = """
        SELECT
            id,
            admin_id,
            responder_id,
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
    if admin_id is not None:
        conditions.append("admin_id = %s")
        params.append(admin_id)
    if responder_id is not None:
        conditions.append("responder_id = %s")
        params.append(responder_id)
    if user_type:
        conditions.append("user_type = %s")
        params.append(user_type)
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
    query += f" ORDER BY created_at DESC LIMIT {limit}"
    cursor.execute(query, tuple(params))
    logs = [
        {
            "id": row[0],
            "admin_id": row[1],
            "responder_id": row[2],
            "user_type": row[3],
            "role": row[4],
            "action_type": row[5],
            "description": row[6],
            "related_id": row[7],
            "created_at": row[8].strftime("%Y-%m-%d %H:%M:%S"),
            "user_name": row[9],
            "user_photo": row[10]
        }
        for row in cursor.fetchall()
    ]
    cursor.close()
    conn.close()
    return logs