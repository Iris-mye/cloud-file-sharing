from fastapi import APIRouter

from app.api.v1.admin import router as admin_router
from app.api.v1.attributes import router as attributes_router
from app.api.v1.files import router as files_router
from app.api.v1.log_router import router as log_router
from app.modules.user.router import router as user_router

router = APIRouter()
router.include_router(user_router)
router.include_router(files_router)
router.include_router(admin_router)
router.include_router(log_router)
router.include_router(attributes_router)
