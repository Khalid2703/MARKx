from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.models.base import Base


class IdeationBox(Base):
	__tablename__ = "ideation_box"

	# Updated schema to match MySQL table definition
	idea_id = Column(Integer, primary_key=True, autoincrement=True)
	user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
	title = Column(String(255), nullable=True)
	description = Column(Text, nullable=False)
	attachment_url = Column(Text, nullable=True)
	created_at = Column(DateTime, server_default=func.current_timestamp(), nullable=True)

	# Relationship back to User
	user = relationship("User", back_populates="ideas")

