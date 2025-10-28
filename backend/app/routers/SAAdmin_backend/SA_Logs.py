from fastapi import APIRouter, Query, HTTPException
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

@router.get("/admin/all_logs")
def fetch_all_logs(
    action_type: str = Query(None),
    name: str = Query(None),
    user_type: str = Query(None),
    order_by: str = Query("created_at"),
    order_dir: str = Query("DESC"),
    limit: int = Query(200)
):
    conn = get_db_conn()
    cur = conn.cursor()
    try:
        # Unified query for both tables, now includes id
        query = """
            SELECT
                l.id,
                l.user_name,
                l.role,
                l.user_type,
                l.action_type,
                l.description,
                l.created_at,
                'admin' as source
            FROM admin_responder_logs l
            UNION ALL
            SELECT
                s.id,
                s.name as user_name,
                'superadmin' as role,
                'superadmin' as user_type,
                s.action_type,
                s.description,
                s.created_at,
                'superadmin' as source
            FROM superadmin_logs s
        """
        params = []
        conditions = []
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
            query = f"SELECT * FROM ({query}) AS all_logs WHERE " + " AND ".join(conditions)
        query += f" ORDER BY created_at {order_dir} LIMIT %s"
        params.append(limit)
        cur.execute(query, tuple(params))
        logs = []
        for row in cur.fetchall():
            logs.append({
                "id": row[0],
                "user_name": row[1] or "",
                "role": row[2] or "",
                "user_type": row[3] or "",
                "action_type": row[4] or "",
                "description": row[5] or "",
                "created_at": row[6].strftime("%Y-%m-%d %H:%M:%S") if row[6] else "",
                "source": row[7]
            })
        return logs
    finally:
        cur.close()
        conn.close()

@router.delete("/admin/delete_log")
def delete_log(log_id: int, source: str = Query(..., regex="^(superadmin|admin)$")):
    conn = get_db_conn()
    cur = conn.cursor()
    try:
        if source == "superadmin":
            cur.execute("DELETE FROM superadmin_logs WHERE id = %s", (log_id,))
        elif source == "admin":
            cur.execute("DELETE FROM admin_responder_logs WHERE id = %s", (log_id,))
        else:
            raise HTTPException(status_code=400, detail="Invalid source")
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Log not found")
        conn.commit()
        return {"success": True}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cur.close()
        conn.close()