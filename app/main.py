import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes import qkd, users, sessions, attacks

app = FastAPI(
    title="CloudQKD API",
    description="Multi-User Secure Quantum Key Exchange with Attack Visualization",
    version="1.0.0"
)

ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router,    prefix="/api/users",    tags=["Users"])
app.include_router(sessions.router, prefix="/api/sessions", tags=["Sessions"])
app.include_router(qkd.router,      prefix="/api/qkd",      tags=["QKD"])
app.include_router(attacks.router,  prefix="/api/attacks",  tags=["Attacks"])

@app.get("/")
def root():
    return {"message": "CloudQKD Backend Running", "version": "1.0.0"}

@app.get("/health")
def health():
    return {"status": "ok"}
