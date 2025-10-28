from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from datetime import datetime, timedelta
import random
import string
import psycopg2
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

router = APIRouter()

DB_HOST = "localhost"
DB_NAME = "SmartSurveillanceSystem"
DB_USER = "postgres"
DB_PASS = "0910"

def get_db_conn():
    return psycopg2.connect(
        host=DB_HOST,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASS
    )

def send_verification_email(to_email, subject, body):
    from_email = "devpinalaya@gmail.com"
    password = "syax etwg zcru bmbc"
    import smtplib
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

class RegistrationRequest(BaseModel):
    full_name: str
    email: str
    phone: str
    username: str
    password: str
    role: str = "Responder"
    address: str = ""
    assigned_at: str = "Let admin decide"

class OTPValidateRequest(BaseModel):
    email: str
    otp: str

@router.post("/registration/request_otp")
def registration_request_otp(data: RegistrationRequest):
    conn = get_db_conn()
    cursor = conn.cursor()
    try:
        # Check for duplicate email/username in pending or active
        cursor.execute("SELECT id FROM pending_responders WHERE email=%s OR username=%s", (data.email, data.username))
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="Email or username already exists (pending).")
        cursor.execute("SELECT id FROM responders WHERE email=%s OR username=%s", (data.email, data.username))
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="Email or username already exists (active).")

        otp = ''.join(random.choices(string.digits, k=6))
        expires_at = datetime.utcnow() + timedelta(minutes=10)
        cursor.execute("""
            INSERT INTO registration_otps (email, otp, expires_at, data)
            VALUES (%s, %s, %s, %s)
        """, (data.email, otp, expires_at, json.dumps(data.dict())))
        conn.commit()

        subject = "Your Registration OTP"
        body = f"Your OTP code is: {otp}\nThis code will expire in 10 minutes."
        send_verification_email(data.email, subject, body)

        return {"success": True, "message": "OTP sent to email."}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()

@router.post("/registration/validate_otp")
def registration_validate_otp(data: OTPValidateRequest):
    conn = get_db_conn()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT id, otp, expires_at, data FROM registration_otps
            WHERE email=%s AND otp=%s
            ORDER BY expires_at DESC LIMIT 1
        """, (data.email, data.otp))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=400, detail="Invalid or expired OTP.")
        _, otp, expires_at, reg_data_json = row
        if datetime.utcnow() > expires_at:
            raise HTTPException(status_code=400, detail="OTP expired.")

        reg_data = json.loads(reg_data_json)
        cursor.execute("""
            INSERT INTO pending_responders (full_name, email, phone, username, password, role, address, assigned_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            reg_data['full_name'],
            reg_data['email'],
            reg_data['phone'],
            reg_data['username'],
            reg_data['password'],
            reg_data['role'],
            reg_data['address'],
            reg_data['assigned_at']
        ))
        cursor.execute("DELETE FROM registration_otps WHERE id=%s", (row[0],))
        conn.commit()
        return {"success": True, "message": "Registration validated and saved."}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()