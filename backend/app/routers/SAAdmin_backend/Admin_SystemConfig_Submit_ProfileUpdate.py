# ...existing code...
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
import psycopg2
import os
from uuid import uuid4
from fastapi.responses import FileResponse


router = APIRouter()

ADMIN_PIC_DIR = r"C:\Users\Acer\Desktop\SmartSurveillanceSystem\backend\AdminProfilePicture"
os.makedirs(ADMIN_PIC_DIR, exist_ok=True)


def get_db_conn():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        dbname=os.environ.get("DB_NAME", "SmartSurveillanceSystem"),
        user=os.environ.get("DB_USER", "postgres"),
        password=os.environ.get("DB_PASS", "0910")
    )

@router.get("/admin/profile/photo/{filename}")
def get_profile_photo(filename: str):
    file_path = os.path.join(ADMIN_PIC_DIR, filename)
    if not os.path.isfile(file_path):
        raise HTTPException(status_code=404, detail="Photo not found")
    return FileResponse(file_path)
    
@router.post("/admin/profile/update")
async def update_admin_profile(
    admin_id: str = Form(...),
    full_name: str = Form(...),
    photo_file: UploadFile = File(None)
):
    try:
        admin_id_int = int(admin_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid admin_id")
    conn = get_db_conn()
    cursor = conn.cursor()
    saved_filename = None
    try:
        if photo_file:
            original_name = os.path.basename(photo_file.filename or "")
            _, ext = os.path.splitext(original_name)
            ext = ext if ext else ".png"
            saved_filename = f"{uuid4().hex}{ext}"
            save_path = os.path.join(ADMIN_PIC_DIR, saved_filename)
            contents = await photo_file.read()
            with open(save_path, "wb") as f:
                f.write(contents)
            cursor.execute(
                "UPDATE admin_users SET full_name = %s, photo = %s WHERE id = %s",
                (full_name, saved_filename, admin_id_int)
            )
        else:
            cursor.execute(
                "UPDATE admin_users SET full_name = %s WHERE id = %s",
                (full_name, admin_id_int)
            )
        conn.commit()
        return {"success": True, "photo": saved_filename}
    except Exception as e:
        conn.rollback()
        if saved_filename:
            try:
                os.remove(os.path.join(ADMIN_PIC_DIR, saved_filename))
            except Exception:
                pass
        raise HTTPException(status_code=400, detail=f"Error updating admin profile: {e}")
    finally:
        cursor.close()
        conn.close()