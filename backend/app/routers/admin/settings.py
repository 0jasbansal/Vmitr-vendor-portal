from typing import Dict
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.settings import PlatformSetting
from app.models.admin import AdminUser
from app.services.auth_service import get_current_admin

router = APIRouter()

@router.get("/")
async def get_settings(
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    result = await db.execute(select(PlatformSetting))
    settings = result.scalars().all()
    return {s.key: s.value for s in settings}

@router.put("/")
async def update_settings(
    settings_update: Dict[str, str],
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    for key, value in settings_update.items():
        result = await db.execute(select(PlatformSetting).where(PlatformSetting.key == key))
        setting = result.scalars().first()
        
        if setting:
            setting.value = value
        else:
            db.add(PlatformSetting(key=key, value=value))
            
    await db.commit()
    
    # Return updated settings
    result = await db.execute(select(PlatformSetting))
    settings = result.scalars().all()
    return {s.key: s.value for s in settings}
