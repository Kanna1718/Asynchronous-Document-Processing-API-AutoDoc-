from sqlalchemy import Column, Integer, String, Text, DateTime,Float,JSON,ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from .session import Base
from pgvector.sqlalchemy import Vector

class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    owner = Column(Integer,ForeignKey("users.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    extracted_text = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    doc_type = Column(String(50), nullable=True)
    summary = Column(Text, nullable=True)
    embedding = Column(Vector(384))

    # One-to-many relationship
    user = relationship("User", back_populates="documents")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True)
    email = Column(String(100), unique=True, index=True)
    password = Column(String(255), nullable=False)

    # Connect back to User
    documents = relationship("Document", back_populates="user")

