from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.models.base import Base


class Login(Base):
	__tablename__ = "USR_LOGIN_TBL"

	# Auto-increment primary key similar to S_NO counter
	id = Column("S_NO", Integer, primary_key=True, autoincrement=True)
	trans_uuid = Column("TRANS_UUID", String(36), nullable=False)
	usr_name = Column("USR_NAME", String(100), nullable=False)
	email_id = Column("EMAIL_ID", String(255), nullable=False)
	tmstp = Column("TMSTP", DateTime, server_default=func.current_timestamp(), nullable=True)
	activity_desc = Column("ACTIVITY_DESC", String(255), nullable=True)
	# New fields
	user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
	activity_type = Column(String(50), nullable=True)

	# Relationship
	user = relationship("User", back_populates="logins")
