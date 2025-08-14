from sqlalchemy.orm import Session
from app.models.login import Login


def insert_login(session: Session, login: Login) -> int:
	session.add(login)
	session.commit()
	session.refresh(login)
	return login.id
