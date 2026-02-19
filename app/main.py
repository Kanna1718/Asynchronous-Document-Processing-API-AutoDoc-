from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1.routers import router
from app.api.v1.routes_auth import router as auth_router

app = FastAPI(title="AutoDocFlow")
app.include_router(router,prefix="/api/v1")
app.include_router(auth_router,prefix="/api/v1")
origins = [
    "http://localhost:5173",  # Your React frontend
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,  # lock this down in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.get("/")
async def read_root():
    return {"message": "Hello FastAPI — AutoDocFlow"}

