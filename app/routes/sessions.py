from fastapi import APIRouter, HTTPException
from app.models.schemas import SessionCreate, SessionResponse
from app.core import store

router = APIRouter()


@router.post("/", response_model=SessionResponse, summary="Create a key exchange session")
def create_session(body: SessionCreate):
    if not store.get_user(body.alice_id):
        raise HTTPException(404, f"Alice (user_id={body.alice_id}) not found.")
    if not store.get_user(body.bob_id):
        raise HTTPException(404, f"Bob (user_id={body.bob_id}) not found.")
    if body.alice_id == body.bob_id:
        raise HTTPException(400, "Alice and Bob must be different users.")

    session = store.create_session(
        alice_id=body.alice_id,
        bob_id=body.bob_id,
        n_qubits=body.n_qubits,
        eve_enabled=body.eve_enabled,
        eve_rate=body.eve_rate,
    )
    return session


@router.get("/{session_id}", response_model=SessionResponse, summary="Get session details")
def get_session(session_id: str):
    session = store.sessions.get(session_id)
    if not session:
        raise HTTPException(404, "Session not found.")
    return session


@router.get("/", summary="List all sessions")
def list_sessions():
    return list(store.sessions.values())
