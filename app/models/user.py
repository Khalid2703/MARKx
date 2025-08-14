from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.models.base import Base


class User(Base):
	__tablename__ = "users"

	id = Column(Integer, primary_key=True, autoincrement=True)
	azure_oid = Column(String(128), unique=True, nullable=False)
	name = Column(String(255), nullable=False)
	email = Column(String(255), unique=True, nullable=False)
	job_title = Column(String(255))
	upn = Column(String(255))
	tenant_id = Column(String(128))
	# New fields
	profile_pic_url = Column(String(512))
	created_at = Column(DateTime, server_default=func.current_timestamp(), nullable=False)

	# Relationships
	logins = relationship("Login", back_populates="user", cascade="all, delete-orphan")
	ideas = relationship("IdeationBox", back_populates="user", cascade="all, delete-orphan")

