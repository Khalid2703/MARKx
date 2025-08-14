import os
from dotenv import load_dotenv
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import RedirectResponse, StreamingResponse
from authlib.integrations.starlette_client import OAuth
from app.service.auth_service import record_authenticated_user

load_dotenv()

router = APIRouter()

oauth = OAuth()

oauth.register(
	name='microsoft',
	client_id=os.getenv("CLIENT_ID"),
	client_secret=os.getenv("CLIENT_SECRET"),
	# Use OIDC discovery so jwks_uri is available for ID token validation
	server_metadata_url=f"{os.getenv('AUTHORITY')}/v2.0/.well-known/openid-configuration",
	api_base_url="https://graph.microsoft.com/v1.0/",
	client_kwargs={'scope': os.getenv("SCOPE", "openid profile email offline_access User.Read")}
)


@router.get("/login")
async def login(request: Request):
	# Fallback to localhost with current PORT if REDIRECT_URI isn't set
	redirect_uri = os.getenv("REDIRECT_URI") or f"http://localhost:{os.getenv('PORT', '3000')}/callback-microsoft"
	return await oauth.microsoft.authorize_redirect(request, redirect_uri)


@router.get("/callback-microsoft")
async def auth_callback(request: Request):
    try:
        token = await oauth.microsoft.authorize_access_token(request)
        profile: dict = {}

        id_token_ok = False
        userinfo_status = None
        graph_status = None

        # Some flows or policies may not return id_token; handle gracefully
        try:
            id_token_claims = await oauth.microsoft.parse_id_token(request, token)
            if id_token_claims:
                profile.update(id_token_claims)
                id_token_ok = True
        except Exception:
            # Ignore and rely on Graph below
            pass

        # Try standard OIDC userinfo endpoint next
        if not profile:
            try:
                userinfo = await oauth.microsoft.userinfo(token=token)
                if userinfo:
                    # Some implementations return a dict-like wrapper
                    ui_dict = dict(userinfo)
                    profile.update(ui_dict)
                    userinfo_status = 200
            except Exception:
                # best-effort only
                userinfo_status = -1

        # If we couldn't get a reliable email from previous steps, fetch Graph /me
        email_like = (
            profile.get("preferred_username")
            or profile.get("email")
            or profile.get("mail")
            or profile.get("userPrincipalName")
        )
        if not email_like:
            resp = await oauth.microsoft.get("me", token=token)
            if resp and resp.status_code == 200:
                me_data = resp.json()
                # Merge, keeping ID token values where present
                for k, v in me_data.items():
                    profile.setdefault(k, v)
                graph_status = 200
            else:
                graph_status = getattr(resp, "status_code", None)

        # Persist user and record login
        login_id = record_authenticated_user(profile)

        # Store access token in session for subsequent Graph calls (e.g., user photo)
        try:
            request.session["ms_token"] = token
        except Exception:
            pass

        return {"access_token": token.get('access_token'), "user": profile, "login_id": login_id}
    except Exception as exc:
        # Surface the error and include hints from fallbacks
        raise HTTPException(status_code=400, detail=f"OAuth callback failed: {exc}. id_token_ok={id_token_ok} userinfo_status={userinfo_status} graph_status={graph_status}")



@router.get("/user-photo")
async def user_photo(request: Request):
    token = request.session.get("ms_token")
    if not token:
        # Not authenticated in this session; start login flow
        redirect_uri = os.getenv("REDIRECT_URI") or f"http://localhost:{os.getenv('PORT', '3000')}/callback-microsoft"
        return await oauth.microsoft.authorize_redirect(request, redirect_uri)

    # Try sized photo first for faster load; fall back to original
    resp = await oauth.microsoft.get("me/photos/48x48/$value", token=token)
    if not resp or resp.status_code >= 400:
        resp = await oauth.microsoft.get("me/photo/$value", token=token)

    if resp and resp.status_code == 200:
        content_type = resp.headers.get("Content-Type", "image/jpeg")
        return StreamingResponse(iter([resp.content]), media_type=content_type)

    # No photo available
    return StreamingResponse(iter([b""]), media_type="application/octet-stream", status_code=204)