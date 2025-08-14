from sqlalchemy.orm import Session
from sqlalchemy import select
from app.models.user import User


def get_or_create_user(session: Session, *, azure_oid: str, name: str, email: str, job_title: str | None = None, upn: str | None = None, tenant_id: str | None = None) -> User:
	stmt = select(User).where(User.azure_oid == azure_oid)
	user = session.execute(stmt).scalars().first()
	if user:
		return user

	user = User(
		azure_oid=azure_oid,
		name=name,
		email=email,
		job_title=job_title,
		upn=upn,
		tenant_id=tenant_id,
	)
	session.add(user)
	session.commit()
	session.refresh(user)
	return user

