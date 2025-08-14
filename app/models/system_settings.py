from sqlalchemy import Column, Integer, String
from app.models.base import Base


class SystemSettings(Base):
	__tablename__ = "system_settings"

	id = Column(Integer, primary_key=True, autoincrement=True)
	setting_key = Column(String(100), unique=True, nullable=False)
	setting_value = Column(String(1000), nullable=True)

