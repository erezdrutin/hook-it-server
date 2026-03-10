from fastapi import APIRouter

from services.hook_core.integrations.google_workspace.licenses.router import router as licenses_router
from services.hook_core.integrations.google_workspace.users.router import router as users_router

router = APIRouter()
router.include_router(users_router)
router.include_router(licenses_router, prefix="/licenses")
