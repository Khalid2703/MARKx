from sqlalchemy.orm import Session
from app.config.db import SessionLocal
from app.dao.user_dao import get_or_create_user
from app.service.login_service import insert_login


def record_authenticated_user(profile: dict) -> int:
    """Persist user (create if needed) and record login. Returns login S_NO.

    Robustly derives identifiers and email to avoid DB integrity errors across
    different Microsoft tenant configurations.
    """
    session: Session = SessionLocal()
    try:
        # Identify the user consistently
        azure_oid = (
            profile.get("oid")
            or profile.get("sub")
            or profile.get("id")
            or profile.get("userPrincipalName")
            or profile.get("preferred_username")
            or profile.get("email")
            or profile.get("mail")
        )

        # Name fallbacks
        name = (
            profile.get("name")
            or profile.get("displayName")
            or (
                (profile.get("given_name") and profile.get("family_name"))
                and f"{profile.get('given_name')} {profile.get('family_name')}"
            )
            or profile.get("userPrincipalName")
            or profile.get("preferred_username")
            or "Unknown"
        )

        # Email fallbacks
        email = (
            profile.get("preferred_username")
            or profile.get("email")
            or profile.get("mail")
            or profile.get("userPrincipalName")
            or None
        )

        job_title = profile.get("jobTitle")
        upn = profile.get("userPrincipalName")
        tenant_id = profile.get("tid") or profile.get("tenantId")

        if not azure_oid:
            raise ValueError("Unable to determine a stable user identifier (oid/sub/id/upn/email)")
        if not email:
            # Use identifier as last-resort placeholder to satisfy NOT NULL
            email = str(azure_oid)

        user = get_or_create_user(
            session,
            azure_oid=str(azure_oid),
            name=str(name),
            email=str(email),
            job_title=job_title,
            upn=upn,
            tenant_id=tenant_id,
        )

        # Also record a login activity row and link FK
        return insert_login(user.name, user.email, user_id=user.id, activity_type="login")
    finally:
        session.close()

