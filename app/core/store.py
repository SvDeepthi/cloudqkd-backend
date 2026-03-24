"""
Simple in-memory store — no database needed for the hackathon.
Replace with SQLite / PostgreSQL for production.
"""
from typing import Optional
import uuid
from datetime import datetime

# ----- Users -----
users: dict[str, dict] = {}   # user_id -> user record

# ----- Sessions (key exchange sessions) -----
sessions: dict[str, dict] = {}   # session_id -> session record

# ----- QKD Results -----
qkd_results: dict[str, dict] = {}   # session_id -> QKD result

# ----- Attack Logs -----
attack_logs: list[dict] = []


def create_user(username: str, role: str = "user") -> dict:
    uid = str(uuid.uuid4())
    user = {
        "user_id":    uid,
        "username":   username,
        "role":       role,
        "created_at": datetime.utcnow().isoformat(),
        "sessions":   [],
    }
    users[uid] = user
    return user


def get_user(user_id: str) -> Optional[dict]:
    return users.get(user_id)


def get_user_by_name(username: str) -> Optional[dict]:
    return next((u for u in users.values() if u["username"] == username), None)


def create_session(alice_id: str, bob_id: str, n_qubits: int = 100,
                   eve_enabled: bool = False, eve_rate: float = 1.0) -> dict:
    sid = str(uuid.uuid4())
    session = {
        "session_id":  sid,
        "alice_id":    alice_id,
        "bob_id":      bob_id,
        "n_qubits":    n_qubits,
        "eve_enabled": eve_enabled,
        "eve_rate":    eve_rate,
        "status":      "pending",   # pending | running | completed | aborted
        "created_at":  datetime.utcnow().isoformat(),
        "completed_at": None,
    }
    sessions[sid] = session
    users[alice_id]["sessions"].append(sid)
    if bob_id in users:
        users[bob_id]["sessions"].append(sid)
    return session


def store_qkd_result(session_id: str, result: dict) -> None:
    qkd_results[session_id] = result
    if session_id in sessions:
        sessions[session_id]["status"]       = "completed"
        sessions[session_id]["completed_at"] = datetime.utcnow().isoformat()
    if result.get("attack_detected"):
        attack_logs.append({
            "session_id":  session_id,
            "qber":        result["qber"],
            "timestamp":   datetime.utcnow().isoformat(),
            "eve_present": result["eve_present"],
        })
