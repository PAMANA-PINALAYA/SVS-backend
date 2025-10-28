from fastapi import APIRouter, Query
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

@router.post("/superadmin/log_action")
def log_superadmin_action(
    admin_id: int,
    action_type: str,
    description: str,
    related_id: int = None,
    name: str = None
):
    if not name:
        name = get_superadmin_name(admin_id)
    conn = get_db_conn()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO superadmin_logs (admin_id, action_type, description, name)
            VALUES (%s, %s, %s, %s)
        """, (admin_id, action_type, description, name))
        conn.commit()
        return {"success": True}
    finally:
        cursor.close()
        conn.close()
        
@router.get("/superadmin/get_superadmin_name")
def get_superadmin_name(superadmin_id: int):
    conn = get_db_conn()
    cursor = conn.cursor()
    cursor.execute("SELECT full_name FROM superadmin_users WHERE id = %s", (superadmin_id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    return row[0] if row else "Unknown SuperAdmin"

@router.get("/superadmin/logs")
def get_logs(
    admin_id: int = Query(None),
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
            action_type,
            description,
            created_at,
            name
        FROM superadmin_logs
    """
    params = []
    conditions = []
    if admin_id:
        conditions.append("admin_id = %s")
        params.append(admin_id)
    if action_type:
        conditions.append("action_type = %s")
        params.append(action_type)
    if name:
        conditions.append("LOWER(name) LIKE %s")
        params.append(f"%{name.lower()}%")
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += f" ORDER BY created_at DESC LIMIT {limit}"
    cursor.execute(query, tuple(params))
    logs = [
        {
            "id": row[0],
            "admin_id": row[1],
            "action_type": row[2],
            "description": row[3],
            "created_at": row[4].strftime("%Y-%m-%d %H:%M:%S"),
            "name": row[5]
        }
        for row in cursor.fetchall()
    ]
    cursor.close()
    conn.close()
    return logs