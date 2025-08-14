import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

load_dotenv()


def _coalesce(*values):
	for v in values:
		if v:
			return v
	return None


def _build_database_url() -> str:
	# Full URLs first
	database_url = _coalesce(
		os.getenv("DATABASE_URL"),
		os.getenv("MYSQL_ADDON_URI"),
		os.getenv("MYSQL_URL"),
	)
	if database_url:
		# Normalize scheme to ensure PyMySQL driver is used
		if database_url.startswith("mysql://"):
			return database_url.replace("mysql://", "mysql+pymysql://", 1)
		return database_url

	# Compose from discrete values
	host = _coalesce(os.getenv("MYSQL_ADDON_HOST"), os.getenv("MYSQL_HOST"), "localhost")
	port = int(_coalesce(os.getenv("MYSQL_ADDON_PORT"), os.getenv("MYSQL_PORT"), "3306"))
	database = _coalesce(os.getenv("MYSQL_ADDON_DB"), os.getenv("MYSQL_DATABASE"), "markx")
	user = _coalesce(os.getenv("MYSQL_ADDON_USER"), os.getenv("MYSQL_USER"), "root")
	password = _coalesce(os.getenv("MYSQL_ADDON_PASSWORD"), os.getenv("MYSQL_PASSWORD"), "")
	driver = os.getenv("MYSQL_DRIVER", "pymysql")

	return f"mysql+{driver}://{user}:{password}@{host}:{port}/{database}"


DATABASE_URL = _build_database_url()
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
