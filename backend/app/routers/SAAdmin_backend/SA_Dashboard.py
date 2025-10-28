from fastapi import APIRouter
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

@router.get("/admin/dashboard/summary")
def dashboard_summary():
    conn = get_db_conn()
    cursor = conn.cursor()
    result = {
        "total_users": 0,
        "total_devices": 0,
        "pending_reports": 0,
        "logs_today": 0,
        "emergency_contacts": 0,
        "notifications_today": 0
    }
    try:
        # Total Users
        try:
            cursor.execute("SELECT COUNT(*) FROM admin_users")
            admins = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM responders")
            responders = cursor.fetchone()[0]
            result["total_users"] = admins + responders
        except Exception:
            pass

        # Total Devices (working cctv_cameras)
        try:
            cursor.execute("SELECT COUNT(*) FROM cctv_cameras WHERE status='working'")
            result["total_devices"] = cursor.fetchone()[0]
        except Exception:
            pass

        # Pending Reports
        try:
            cursor.execute("SELECT COUNT(*) FROM responders_report WHERE status='Pending'")
            result["pending_reports"] = cursor.fetchone()[0]
        except Exception:
            pass

        # Logs Today
        try:
            cursor.execute("SELECT COUNT(*) FROM system_logs WHERE DATE(event_time) = CURRENT_DATE")
            result["logs_today"] = cursor.fetchone()[0]
        except Exception:
            pass

        # Emergency Contacts
        try:
            cursor.execute("SELECT COUNT(*) FROM emergency_contacts")
            result["emergency_contacts"] = cursor.fetchone()[0]
        except Exception:
            pass

        # Notifications Today
        try:
            cursor.execute("SELECT COUNT(*) FROM admin_notifications WHERE DATE(created_at) = CURRENT_DATE")
            result["notifications_today"] = cursor.fetchone()[0]
        except Exception:
            pass

        return result
    finally:
        cursor.close()
        conn.close()