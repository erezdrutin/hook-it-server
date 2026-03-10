from fastapi import APIRouter

from services.hook_core.integrations.dep.router import router as dep_router
from services.hook_core.integrations.google_workspace.router import router as gws_router
from services.hook_core.integrations.jamf.router import router as jamf_router
from services.hook_core.integrations.jira.router import router as jira_router
from services.hook_core.integrations.jumpcloud.router import router as jumpcloud_router
from services.hook_core.integrations.microsoft_entra_id.router import router as entra_router
from services.hook_core.integrations.microsoft_intune.router import router as intune_router
from services.hook_core.integrations.okta.router import router as okta_router
from services.hook_core.integrations.priority.router import router as priority_router
from services.hook_core.integrations.slack.router import router as slack_router

router = APIRouter()

router.include_router(router=dep_router, prefix="/dep", tags=["DEP"])
router.include_router(router=gws_router, prefix="/google-workspace", tags=["Google Workspace"])
router.include_router(router=entra_router, prefix="/microsoft-entra-id", tags=["Microsoft Entra ID"])
router.include_router(router=jamf_router, prefix="/jamf", tags=["Jamf"])
router.include_router(router=intune_router, prefix="/intune", tags=["Intune"])
router.include_router(router=jira_router, prefix="/jira", tags=["Jira"])
router.include_router(router=jumpcloud_router, prefix="/jumpcloud", tags=["JumpCloud"])
router.include_router(router=okta_router, prefix="/okta", tags=["Okta"])
router.include_router(router=priority_router, prefix="/priority", tags=["Priority"])
router.include_router(router=slack_router, prefix="/slack", tags=["Slack"])
