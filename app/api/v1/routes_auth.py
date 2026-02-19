from fastapi import APIRouter, Body, Depends, HTTPException, status
from app.db.session import Session as create_db_session
from sqlalchemy.orm import Session
from app.models.schema import UserCreate, UserLogin
from app.db.models import User
from app.tokens.jwt import create_access_token, get_current_user
from fastapi.responses import JSONResponse
from passlib.context import CryptContext

# Security
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

router = APIRouter(prefix='/auth', tags=['auth'])

def get_db():
    db = create_db_session()
    try:
        yield db
    finally:
        db.close()

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

@router.post("/signup/")
async def signup(db: Session = Depends(get_db), user: UserCreate = Body(...)):
    try:
        hashed_password = get_password_hash(user.password)
        new_user = User(username=user.username, email=user.email, password=hashed_password)
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except Exception as e:
        db.rollback()
        print(f"❌ Signup Error: {e}")  # DEBUG: Print the actual error
        if "duplicate key value" in str(e):
            raise HTTPException(status_code=400, detail="Username or email already exists")
        raise HTTPException(status_code=500, detail=f"User creation failed: {e}") # DEBUG: Return error in response too
    
    return {'results': 'User created successfully'}


@router.post("/login-checking/")
async def check(current_user: str = Depends(get_current_user)):
    return {'results': f'User {current_user} is logged in', 'user': current_user}


@router.post("/login/")
async def login(db: Session = Depends(get_db), user: UserLogin = Body(...)):
    user_record = db.query(User).filter(User.username == user.username).first()
    
    if not user_record or not verify_password(user.password, user_record.password):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    token = create_access_token(data={"username": user_record.username})
    resp = JSONResponse({'results': f'User {user_record.username} logged in successfully', 'token': token})
    resp.set_cookie(key="access_token", value=token, httponly=True, secure=False, path="/")

    return resp