from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config.db import SessionLocal, engine
from app.models.user import User
from app.models.login import Login
from app.models.ideation import IdeationBox
from app.dao.login_dao import insert_login as dao_insert_login
from app.utils.uuid_generator import generate_uuid


router = APIRouter(prefix="/api", tags=["api"])


# =============================
# Pydantic Schemas
# =============================


class ServerTimeResponse(BaseModel):
	server_time: str


class UserResponse(BaseModel):
	name: str
	email: str
	profile_pic_url: Optional[str] = None


class ActivityItem(BaseModel):
	timestamp: Optional[datetime] = Field(None, alias="tmstp")
	activity_desc: Optional[str] = None
	activity_type: Optional[str] = None


class ActivityCreate(BaseModel):
	activity_desc: Optional[str] = None
	activity_type: Optional[str] = None


class IdeaResponse(BaseModel):
    idea_id: int
    user_id: int
    title: Optional[str] = None
    description: str
    attachment_url: Optional[str] = None
    created_at: Optional[datetime] = None


class IdeaCreate(BaseModel):
    user_id: int
    title: Optional[str] = None
    description: str
    attachment_url: Optional[str] = None


# =============================
# Endpoints
# =============================


@router.get("/server-time", response_model=ServerTimeResponse)
def get_server_time():
	# Prefer MySQL server time; fallback to local time
	try:
		with engine.connect() as conn:
			row = conn.execute(text("SELECT NOW() AS now")).mappings().first()
			if row and row.get("now"):
				return {"server_time": row["now"].isoformat()}
	except Exception:
		pass
	return {"server_time": datetime.now().isoformat()}


@router.get("/user/{user_id}", response_model=UserResponse)
def get_user(user_id: int):
	session: Session = SessionLocal()
	try:
		user = session.get(User, user_id)
		if not user:
			raise HTTPException(status_code=404, detail="User not found")
		return UserResponse(name=user.name, email=user.email, profile_pic_url=user.profile_pic_url)
	finally:
		session.close()


@router.get("/user/{user_id}/activity", response_model=List[ActivityItem])
def get_user_activity(user_id: int):
	session: Session = SessionLocal()
	try:
		stmt = (
			select(Login.tmstp.label("tmstp"), Login.activity_desc, Login.activity_type)
			.where(Login.user_id == user_id)
			.order_by(Login.tmstp.desc())
		)
		rows = session.execute(stmt).all()
		return [
			ActivityItem(tmstp=row.tmstp, activity_desc=row.activity_desc, activity_type=row.activity_type)
			for row in rows
		]
	finally:
		session.close()


@router.post("/user/{user_id}/activity", response_model=ActivityItem)
def create_user_activity(user_id: int, body: ActivityCreate):
	session: Session = SessionLocal()
	try:
		user = session.get(User, user_id)
		if not user:
			raise HTTPException(status_code=404, detail="User not found")

		login = Login(
			activity_desc=body.activity_desc or "User Activity",
			activity_type=body.activity_type or "activity",
			email_id=user.email,
			trans_uuid=generate_uuid(),
			usr_name=user.name,
			user_id=user.id,
		)
		# Use DAO to insert for consistency
		new_id = dao_insert_login(session, login)
		created = session.get(Login, new_id)
		return ActivityItem(tmstp=created.tmstp, activity_desc=created.activity_desc, activity_type=created.activity_type)
	finally:
		session.close()


@router.get("/ideas", response_model=List[IdeaResponse])
def get_ideas():
	session: Session = SessionLocal()
	try:
		ideas = session.execute(select(IdeationBox)).scalars().all()
		return [
			IdeaResponse(
				idea_id=i.idea_id,
				user_id=i.user_id,
				title=i.title,
				description=i.description,
				attachment_url=i.attachment_url,
				created_at=i.created_at,
			)
			for i in ideas
		]
	finally:
		session.close()


@router.post("/ideas", response_model=IdeaResponse)
def create_idea(body: IdeaCreate):
	session: Session = SessionLocal()
	try:
		# Ensure user exists
		user = session.get(User, body.user_id)
		if not user:
			raise HTTPException(status_code=404, detail="User not found")

		idea = IdeationBox(
			user_id=body.user_id,
			title=body.title,
			description=body.description,
			attachment_url=body.attachment_url,
		)
		session.add(idea)
		session.commit()
		session.refresh(idea)
		return IdeaResponse(
			idea_id=idea.idea_id,
			user_id=idea.user_id,
			title=idea.title,
			description=idea.description,
			attachment_url=idea.attachment_url,
			created_at=idea.created_at,
		)
	finally:
		session.close()


