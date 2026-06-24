import os
import uuid
from pathlib import Path
from typing import List, Optional
import aiofiles
from fastapi import HTTPException, UploadFile, status
from app.config import settings

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}


def is_allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


async def save_upload_file(upload_file: UploadFile, subfolder: str = "") -> str:
    if not is_allowed_file(upload_file.filename):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File extension not allowed. Allowed: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    upload_file.file.seek(0, 2)
    file_size = upload_file.file.tell()
    upload_file.file.seek(0)

    if file_size > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Maximum size is {settings.MAX_UPLOAD_SIZE / (1024*1024):.1f} MB",
        )

    base_dir = Path(settings.UPLOAD_DIR)
    target_dir = base_dir / subfolder if subfolder else base_dir
    target_dir.mkdir(parents=True, exist_ok=True)

    ext = upload_file.filename.rsplit(".", 1)[1].lower()
    unique_filename = f"{uuid.uuid4().hex}.{ext}"
    file_path = target_dir / unique_filename

    async with aiofiles.open(file_path, "wb") as out_file:
        while content := await upload_file.read(1024 * 1024):
            await out_file.write(content)

    relative_path = f"{subfolder}/{unique_filename}" if subfolder else unique_filename
    return f"/uploads/{relative_path}"


async def save_multiple_upload_files(files: List[UploadFile], subfolder: str = "") -> List[str]:
    saved_paths = []
    for file in files:
        if file.filename:
            path = await save_upload_file(file, subfolder)
            saved_paths.append(path)
    return saved_paths


def delete_file(file_path: str) -> bool:
    if not file_path:
        return False
    clean_path = file_path.lstrip("/")
    path = Path(clean_path)
    if path.exists() and path.is_file():
        try:
            path.unlink()
            return True
        except OSError:
            pass
    return False
