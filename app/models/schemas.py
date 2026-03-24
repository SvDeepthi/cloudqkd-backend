from pydantic import BaseModel, Field
from typing import Optional


class UserCreate(BaseModel):
    username: str = Field(..., min_length=2, max_length=50, example="alice")
    role: str = Field(default="user", example="user")


class UserResponse(BaseModel):
    user_id:    str
    username:   str
    role:       str
    created_at: str


class SessionCreate(BaseModel):
    alice_id:    str = Field(..., example="uuid-alice")
    bob_id:      str = Field(..., example="uuid-bob")
    n_qubits:    int = Field(default=100, ge=10, le=1000,
                             description="Number of qubits to transmit (10–1000)")
    eve_enabled: bool  = Field(default=False,
                               description="Simulate an eavesdropper (Eve)")
    eve_rate:    float = Field(default=1.0, ge=0.0, le=1.0,
                               description="Fraction of qubits Eve intercepts (0–1)")


class SessionResponse(BaseModel):
    session_id:   str
    alice_id:     str
    bob_id:       str
    n_qubits:     int
    eve_enabled:  bool
    eve_rate:     float
    status:       str
    created_at:   str
    completed_at: Optional[str]


class QKDRunRequest(BaseModel):
    session_id: str


class AttackSimRequest(BaseModel):
    session_id:  str
    eve_rate:    float = Field(default=1.0, ge=0.0, le=1.0)
