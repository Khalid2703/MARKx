import os
import uvicorn
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from starlette.middleware.sessions import SessionMiddleware
from app.config.db import engine
from app.models.base import Base
# Import models so they are registered before create_all
from app.models import login as _login_model  # noqa: F401
from app.models import user as _user_model  # noqa: F401
from app.models import ideation as _ideation_model  # noqa: F401
from app.models import system_settings as _system_settings_model  # noqa: F401
from app.auth.microsoft_oauth import router as ms_router
from app.api.routes import router as api_router


app = FastAPI()

# Create tables on startup
@app.on_event("startup")
def on_startup():
	Base.metadata.create_all(bind=engine)


# Add session middleware required for Authlib OAuth flow
secret_key = os.getenv("SESSION_SECRET") or os.getenv("SECRET_KEY", "dev-secret-change-me")
app.add_middleware(SessionMiddleware, secret_key=secret_key)

app.include_router(ms_router)
app.include_router(api_router)

@app.get("/")
def root():
	return RedirectResponse(url="/login")


if __name__ == "__main__":
	port = int(os.getenv("PORT", "3000"))
	uvicorn.run("main:app", host="0.0.0.0", port=port, reload=False)
