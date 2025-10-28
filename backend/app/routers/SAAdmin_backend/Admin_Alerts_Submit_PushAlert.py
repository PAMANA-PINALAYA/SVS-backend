from fastapi import APIRouter, HTTPException, Body
import psycopg2
import os
from app.routers.SAAdmin_backend.admin_log_helper import log_action

router = APIRouter()

def get_db_conn():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        dbname=os.environ.get("DB_NAME", "SmartSurveillanceSystem"),
        user=os.environ.get("DB_USER", "postgres"),
        password=os.environ.get("DB_PASS", "0910")
    )

@router.get("/admin/locations")
def get_locations():
    conn = get_db_conn()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT DISTINCT assigned_at FROM responders")
        return [row[0] for row in cursor.fetchall()]
    finally:
        cursor.close()
        conn.close()

@router.get("/admin/responders")
def get_responders():
    conn = get_db_conn()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id, full_name, assigned_at FROM responders")
        return [
            {
                "id": row[0],
                "full_name": row[1],
                "assigned_at": row[2] if row[2] is not None else ""
            }
            for row in cursor.fetchall()
        ]
    finally:
        cursor.close()
        conn.close()
        
@router.post("/admin/push_alert")
def push_alert(payload: dict = Body(...)):
    title = payload.get("title")
    message = payload.get("message")
    created_by = payload.get("created_by")
    target_group = payload.get("target_group")
    risk_level = payload.get("risk_level")
    target_location = payload.get("target_location")
    assigned_responder = payload.get("assigned_responder")
    photo = payload.get("photo")

    if not title or not message or not created_by or not target_group or not risk_level:
        raise HTTPException(status_code=400, detail="Missing required fields.")

    conn = get_db_conn()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT full_name FROM admin_users WHERE id = %s", (created_by,))
        admin_row = cursor.fetchone()
        created_by_name = admin_row[0] if admin_row else None

        responder_ids = []
        if target_group == "all":
            cursor.execute("SELECT id FROM responders")
            responder_ids = [row[0] for row in cursor.fetchall()]
        elif target_group == "location" and target_location:
            cursor.execute("SELECT id FROM responders WHERE assigned_at = %s", (target_location,))
            responder_ids = [row[0] for row in cursor.fetchall()]
        elif target_group == "individual" and assigned_responder:
            # Support both single and list of responder IDs
            if isinstance(assigned_responder, list):
                responder_ids = assigned_responder
            else:
                responder_ids = [assigned_responder]
        else:
            raise HTTPException(status_code=400, detail="Invalid target group or missing target.")

        if not responder_ids:
            raise HTTPException(status_code=404, detail="No responders found for the selected group/location.")

        for rid in responder_ids:
            cursor.execute("""
                INSERT INTO admin_alert_pushing 
                    (title, message, created_by, created_by_name, target_group, target_location, assigned_responder, responder_id, risk_level, photo)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                title,
                message,
                created_by,
                created_by_name,
                target_group,
                target_location,
                rid if target_group == "individual" else None,
                rid,
                risk_level,
                photo
            ))
        conn.commit()
        log_action(created_by, "Push Alert", f"Pushed alert '{title}' to group '{target_group}'", None, created_by_name)
        return {"success": True}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()