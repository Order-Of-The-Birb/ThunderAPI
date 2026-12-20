from fastapi import APIRouter, status
from fastapi.responses import RedirectResponse

from config import PRIVACY_POLICY_URL

router = APIRouter(
	prefix = "",
	tags = [],
	responses = {status.HTTP_404_NOT_FOUND: {"description": "Not found"}}
)

@router.get(
	"/privacy",
	description = "Redirects to the privacy policy",
	status_code = status.HTTP_307_TEMPORARY_REDIRECT
)
def privacy_policy():
	return RedirectResponse(PRIVACY_POLICY_URL, status.HTTP_307_TEMPORARY_REDIRECT)

@router.get(
	"/github",
	summary = "Redirects to the github source code",
	status_code = status.HTTP_301_MOVED_PERMANENTLY
)
async def github_redirect():
	return RedirectResponse("https://github.com/Order-Of-The-Birb/ThunderAPI", status.HTTP_301_MOVED_PERMANENTLY)
