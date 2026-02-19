from app.models.schema import DocumentCreate, DocumentModel
from app.db.models import Document, User
from fastapi import APIRouter, Query, Path, Header, Body, File, UploadFile, Depends, BackgroundTasks, HTTPException, status
from app.db.session import Session as create_db_session
import aiofiles
from app.tasks.celery_app import ocr_task, embedding_task
from datetime import datetime
from sqlalchemy.orm import Session
import json, re, os
from app.tokens.jwt import get_current_user
from fastapi import Header, Request
from sqlalchemy import text
from pgvector.sqlalchemy import Vector

router = APIRouter(prefix="/documents", tags=["documents"])

def get_db():
    db = create_db_session()
    try:
        yield db
    finally:
        db.close()

def get_user_docs(db, current_user, doc_id=None, field=None):
    user = db.query(User).filter(User.username == current_user).first()
    if not user:
        return None
    query = db.query(Document).filter(Document.owner == user.id)

    if doc_id:
        doc = query.filter(Document.id == doc_id).first()
        if not doc:
            return None

        # If user wants a specific field
        if field:
            value = getattr(doc, field, None)
            if value is None:
                raise HTTPException(status_code=404, detail=f"Field {field} not found or empty")
            try:
                return json.loads(value) if isinstance(value, str) else value
            except Exception:
                return "Invalid JSON format"
        return doc  # Caller can then pick the one item they need

    return query


@router.get("/search/")
async def search(
    q: str = Query(..., min_length=3), 
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    user = db.query(User).filter(User.username == current_user).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
        
    user_id = user.id

    try:
        # Generate embedding for query
        # Note: In production, consider a shorter timeout or handling if worker is busy
        result = embedding_task.delay(q)
        query_embedding = result.get(timeout=10)
    except Exception as e:
        print(f"Embedding task failed: {e}")
        # Fallback to simple ILIKE search if embedding fails or timeouts?
        # For now, let's just error out or return empty
        raise HTTPException(status_code=503, detail="Search service unavailable")

    sql = text("""
        SELECT id, filename, doc_type, created_at, embedding
        FROM documents
        WHERE owner = :user_id
        ORDER BY embedding <-> (:query_embedding)::vector
        LIMIT :limit
    """)

    results = db.execute(sql, {
        "query_embedding": query_embedding,
        "user_id": user_id,
        "limit": limit
    }).mappings().all()

    matches = []
    for r in results:
        row = dict(r)
        # Convert vector (pgvector) into normal Python list
        if "embedding" in row and hasattr(row["embedding"], "to_list"):
            row["embedding"] = row["embedding"].to_list()
        matches.append(row)

    return {
        "results": [
            {
                "filename": m["filename"],
                "id": m["id"],
                "doctype": m["doc_type"],
                "created_at": m["created_at"]
            } 
            for m in matches
        ]
    }


@router.get("/items/{item_id}/", response_model=DocumentModel)
async def get_item(
    item_id: int = Path(..., gt=0),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    doc = get_user_docs(db, current_user, doc_id=item_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.get("/items/{item_id}/{field}")
async def get_item_field(
    item_id: int = Path(..., gt=0),
    field: str = Path(..., min_length=2),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    value = get_user_docs(db, current_user, doc_id=item_id, field=field)
    if value is None:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return {"results": value}


@router.get("/items/")
async def list_items(
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    results = get_user_docs(db, current_user)
    if results is None: 
         # Means user not found
        raise HTTPException(status_code=401, detail="User not found")
        
    documents = results.all()
    
    return {
        "documents": [
            {
                "filename": result.filename,
                "id": result.id,
                "doctype": result.doc_type,
                "created_at": result.created_at
            }
            for result in documents
        ]
    }


@router.post("/upload-file/")
async def upload_file(
    file: UploadFile = File(...),
    current_user: str = Depends(get_current_user)
):
    upload_dir = "/tmp"
    if not os.path.exists(upload_dir):
        os.makedirs(upload_dir)
        
    file_path = os.path.join(upload_dir, file.filename)

    async with aiofiles.open(file_path, "wb") as f:
        while chunk := await file.read(1024*1024):
            await f.write(chunk)

    return {"filename": file.filename, "message": "File uploaded successfully"}


@router.post("/upload-sync/")
async def upload(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    # 1. Save file locally
    upload_dir = "/tmp"
    file_path = os.path.join(upload_dir, file.filename)
    
    async with aiofiles.open(file_path, "wb") as f:
        while chunk := await file.read(1024*1024):
            await f.write(chunk)

    # 2. Trigger OCR Task (Blocking for demo purposes)
    # In a real production system, you would return a task_id here and let the frontend poll.
    # But for this MVP, we wait to give immediate feedback.
    try:
        result = ocr_task.delay(file_path)
        output = result.get(timeout=60) 
        
        if "error" in output:
             raise HTTPException(status_code=500, detail=f"OCR failed: {output['error']}")
             
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR task failed or timed out: {str(e)}")

    # 3. Clean and parse output
    cleaned = re.sub(r"```(?:json)?|```", "", output.get("extracted", "")).strip()
    try:
        extracted_dict = json.loads(cleaned)
    except json.JSONDecodeError:
        extracted_dict = {"raw_text": cleaned}

    # 4. Generate Embeddings
    try:
        task = embedding_task.delay(cleaned)
        response = task.get(timeout=20)
    except Exception as e:
         print(f"Embedding failed: {e}")
         response = [] # Proceed without embedding or fail?

    # 5. Save to DB
    user = db.query(User).filter(User.username == current_user).first()
    if not user:
         raise HTTPException(status_code=401, detail="User not found")
         
    try:
        doc = Document(
            owner=user.id,
            filename=file.filename,
            extracted_text=extracted_dict,
            created_at=datetime.utcnow(),
            doc_type=output.get("doc_type"),
            summary=output.get("summary"),
            embedding=response
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)

    except Exception as e:
        db.rollback()
        print(f"❌ DB insert failed: {e}") 
        raise HTTPException(status_code=500, detail="Database error during document save")
    
    finally:
        db.close()  

    return {"status": "Finished File Processing", "document_id": doc.id}



