from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from datetime import datetime, timedelta
import random
import string
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.routers.responder_backend.config import get_db_conn

router = APIRouter()

def send_verification_email(to_email, subject, body):
    from_email = "devpinalaya@gmail.com"
    password = "syax etwg zcru bmbc"
    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    try:
        server.login(from_email, password)
        msg = MIMEMultipart()
        msg['From'] = from_email
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))
        server.sendmail(from_email, to_email, msg.as_string())
    except Exception as e:
        print(f"Error sending email: {e}")
        raise HTTPException(status_code=500, detail="Failed to send email.")
    finally:
        server.quit()

class RequestOtpModel(BaseModel):
    email: str

class VerifyOtpModel(BaseModel):
    email: str
    otp: str

class ChangePasswordModel(BaseModel):
    email: str
    otp: str
    new_password: str

@router.post("/settings/request_otp")
def request_otp(data: RequestOtpModel):
    conn = get_db_conn()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id FROM responders WHERE email=%s", (data.email,))
        user = cursor.fetchone()
        if not user:
            raise HTTPException(status_code=404, detail="Email not found.")

        otp = ''.join(random.choices(string.digits, k=6))
        expires_at = datetime.utcnow() + timedelta(minutes=10)
        token = ''.join(random.choices(string.ascii_letters + string.digits, k=32))

        cursor.execute("""
            INSERT INTO password_reset_tokens (email, token, created_at, expires_at, used, responder_id, user_role, failed_attempts)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (data.email, otp, datetime.utcnow(), expires_at, False, user[0], 'responder', 0))
        conn.commit()

        subject = "Your OTP Code for Password Change"
        body = f"Your OTP code is: {otp}\nThis code will expire in 10 minutes."
        send_verification_email(data.email, subject, body)

        return {"success": True, "message": "OTP sent to email."}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()

@router.post("/settings/verify_otp")
def verify_otp(data: VerifyOtpModel):
    conn = get_db_conn()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT id, expires_at, used, failed_attempts, token
            FROM password_reset_tokens
            WHERE email=%s AND token=%s AND used=FALSE
            ORDER BY created_at DESC LIMIT 1
        """, (data.email, data.otp))
        row = cursor.fetchone()
        if not row:
            # Increment failed_attempts for latest token
            cursor.execute("""
                SELECT id, failed_attempts FROM password_reset_tokens
                WHERE email=%s AND used=FALSE
                ORDER BY created_at DESC LIMIT 1
            """, (data.email,))
            latest = cursor.fetchone()
            if latest:
                token_id, failed_attempts = latest
                failed_attempts = (failed_attempts or 0) + 1
                cursor.execute("UPDATE password_reset_tokens SET failed_attempts=%s WHERE id=%s", (failed_attempts, token_id))
                if failed_attempts >= 5:
                    cursor.execute("UPDATE password_reset_tokens SET used=TRUE WHERE id=%s", (token_id,))
            conn.commit()
            raise HTTPException(status_code=400, detail="Invalid or expired OTP.")

        token_id, expires_at, used, failed_attempts, token = row
        if datetime.utcnow() > expires_at:
            cursor.execute("UPDATE password_reset_tokens SET used=TRUE WHERE id=%s", (token_id,))
            conn.commit()
            raise HTTPException(status_code=400, detail="OTP expired.")

        if failed_attempts is not None and failed_attempts >= 5:
            cursor.execute("UPDATE password_reset_tokens SET used=TRUE WHERE id=%s", (token_id,))
            conn.commit()
            raise HTTPException(status_code=400, detail="Too many failed attempts. OTP expired.")

        # If OTP matches, reset failed_attempts
        cursor.execute("UPDATE password_reset_tokens SET failed_attempts=0 WHERE id=%s", (token_id,))
        conn.commit()
        return {"success": True, "message": "OTP verified."}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()

@router.post("/settings/change_password")
def change_password(data: ChangePasswordModel):
    conn = get_db_conn()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT id, expires_at, used, failed_attempts, responder_id
            FROM password_reset_tokens
            WHERE email=%s AND token=%s AND used=FALSE
            ORDER BY created_at DESC LIMIT 1
        """, (data.email, data.otp))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=400, detail="Invalid or expired OTP.")

        token_id, expires_at, used, failed_attempts, responder_id = row
        if datetime.utcnow() > expires_at:
            cursor.execute("UPDATE password_reset_tokens SET used=TRUE WHERE id=%s", (token_id,))
            conn.commit()
            raise HTTPException(status_code=400, detail="OTP expired.")

        if failed_attempts is not None and failed_attempts >= 5:
            cursor.execute("UPDATE password_reset_tokens SET used=TRUE WHERE id=%s", (token_id,))
            conn.commit()
            raise HTTPException(status_code=400, detail="Too many failed attempts. OTP expired.")

        cursor.execute("UPDATE responders SET password=%s WHERE id=%s", (data.new_password, responder_id))
        cursor.execute("UPDATE password_reset_tokens SET used=TRUE WHERE id=%s", (token_id,))
        conn.commit()
        return {"success": True, "message": "Password changed successfully."}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()