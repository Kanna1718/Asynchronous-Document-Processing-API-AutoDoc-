# create_db.py
from app.db.session import Base, engine
from app.db.models import Document

from sqlalchemy import text

with engine.connect() as connection:
    connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    connection.commit()

Base.metadata.create_all(bind=engine)
print("✅ Tables created successfully!")
