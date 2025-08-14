from datetime import datetime
from sqlalchemy.orm import Session

from app.config.db import SessionLocal
from app.dao.login_dao import insert_login as dao_insert_login
from app.models.login import Login
from app.dao.user_dao import get_or_create_user  # noqa: F401
from app.utils.uuid_generator import generate_uuid


def insert_login(username: str, email: str, *, user_id: int | None = None, activity_type: str | None = "login") -> int:
	"""Insert a login record and return the assigned S_NO."""
	session: Session = SessionLocal()
	try:
		login = Login(
			activity_desc="User Login",
			email_id=email,
			trans_uuid=generate_uuid(),
			usr_name=username,
			user_id=user_id,
			activity_type=activity_type,
		)
		return dao_insert_login(session, login)
	finally:
		session.close()

