from fastapi import APIRouter, HTTPException
from app.models.schemas import UserCreate, UserResponse
from app.core import store

router = APIRouter()


@router.post("/", response_model=UserResponse, summary="Register a user (Alice / Bob / Eve)")
def create_user(body: UserCreate):
    if store.get_user_by_name(body.username):
        raise HTTPException(400, f"Username '{body.username}' already exists.")
    user = store.create_user(body.username, body.role)
    return user


@router.get("/{user_id}", response_model=UserResponse, summary="Get user info")
def get_user(user_id: str):
    user = store.get_user(user_id)
    if not user:
        raise HTTPException(404, "User not found.")
    return user


@router.get("/", summary="List all users")
def list_users():
    return list(store.users.values())
