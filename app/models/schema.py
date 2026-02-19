from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Any, List

class DocumentCreate(BaseModel):
    filename : str
    extracted_text : str
    created_at : datetime
    doc_type : str
    date : datetime
    summary : str

class UserCreate(BaseModel):
    username: str
    email: str
    password: str

class UserLogin(BaseModel):
    username: str
    password: str

class DocumentModel(BaseModel):
    id: int
    owner: int
    filename: str
    extracted_text: Any
    created_at: datetime
    doc_type: Optional[str] = None
    summary: Optional[str] = None
    embedding: Optional[List[float]] = None  # Vector(384)

    class Config:
        orm_mode = True
