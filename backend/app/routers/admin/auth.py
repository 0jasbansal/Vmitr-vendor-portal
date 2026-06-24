from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.admin import AdminUser
from app.services.auth_service import create_access_token, create_refresh_token, verify_password

router = APIRouter()


@router.post("/login")
async def admin_login(
    username: str,
    password: str,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(AdminUser).where(AdminUser.username == username))
    admin = result.scalars().first()
    if not admin or not verify_password(password, admin.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    admin.last_login = datetime.utcnow()
    await db.commit()

    access_token = create_access_token(data={"sub": str(admin.id), "role": "admin"})
    refresh_token = create_refresh_token(data={"sub": str(admin.id), "role": "admin"})
    return {"access_token": access_token, "refresh_token": refresh_token, "admin": {"id": admin.id, "username": admin.username}}
