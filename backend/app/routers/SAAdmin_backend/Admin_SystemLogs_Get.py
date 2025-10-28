import psycopg2
import os
from fastapi import APIRouter, Query, HTTPException

router = APIRouter()

def get_db_conn():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        dbname=os.environ.get("DB_NAME", "SmartSurveillanceSystem"),
        user=os.environ.get("DB_USER", "postgres"),
        password=os.environ.get("DB_PASS", "0910")
    )

@router.get("/admin/logs")
def get_logs(
    admin_id: int = Query(None),
    responder_id: int = Query(None),
    user_type: str = Query(None),
    action_type: str = Query(None),
    name: str = Query(None),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    try:
        conn = get_db_conn()
        cur = conn.cursor()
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
        if action_type:
            conditions.append("action_type = %s")
            params.append(action_type)
        if name:
            conditions.append("LOWER(user_name) LIKE %s")
            params.append(f"%{name.lower()}%")
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY created_at DESC"
        query += " LIMIT %s OFFSET %s"
        params.extend([limit, offset])
        cur.execute(query, tuple(params))
        logs = []
        for row in cur.fetchall():
            logs.append({
                "id": row[0],
                "admin_id": row[1],
                "responder_id": row[2],
                "user_type": row[3],
                "role": row[4],
                "action_type": row[5],
                "description": row[6],
                "related_id": row[7],
                "created_at": row[8].strftime("%Y-%m-%d %H:%M:%S") if row[8] else "",
                "user_name": row[9],
                "user_photo": row[10] or "profile.png",
            })
        cur.close()
        conn.close()
        return {"logs": logs}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))