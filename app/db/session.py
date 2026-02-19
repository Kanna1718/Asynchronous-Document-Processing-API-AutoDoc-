# db/session.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv
import os

load_dotenv()

# Use proper driver for newer Python/SQLAlchemy versions
# Default to sqlite or a placeholder if not set to avoid crash on import
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./test.db") 

engine = create_engine(DATABASE_URL)
Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()
