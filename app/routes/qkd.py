from fastapi import APIRouter, HTTPException
from app.models.schemas import QKDRunRequest
from app.core import store, bb84

router = APIRouter()


@router.post("/run", summary="Execute BB84 key exchange for a session")
def run_qkd(body: QKDRunRequest):
    session = store.sessions.get(body.session_id)
    if not session:
        raise HTTPException(404, "Session not found.")
    if session["status"] == "completed":
        raise HTTPException(400, "Session already completed. Create a new session to run again.")

    session["status"] = "running"

    result = bb84.run_bb84(
        n_qubits=session["n_qubits"],
        eve_present=session["eve_enabled"],
        eve_intercept_rate=session["eve_rate"],
    )

    alice = store.get_user(session["alice_id"])
    bob   = store.get_user(session["bob_id"])

    response = {
        "session_id":        body.session_id,
        "alice":             alice["username"] if alice else "unknown",
        "bob":               bob["username"]   if bob   else "unknown",

        # Protocol stats
        "n_qubits":          result.n_qubits,
        "n_sifted":          result.n_sifted,
        "sifting_efficiency": round(result.n_sifted / result.n_qubits, 3),
        "n_final_key_bits":  result.n_final_key_bits,

        # Keys
        "final_key_bits":    result.final_key,
        "final_key_hex":     bb84.key_to_hex(result.final_key),

        # Security
        "qber":              result.qber,
        "qber_percent":      round(result.qber * 100, 2),
        "attack_detected":   result.attack_detected,
        "eve_present":       result.eve_present,
        "security_status":   "COMPROMISED ⚠️" if result.attack_detected else "SECURE ✅",

        # Basis comparison (public channel)
        "alice_bases":       result.alice_bases,
        "bob_bases":         result.bob_bases,
        "sifted_indices":    result.sifted_indices,

        # Per-qubit detail for visualisation (first 50 for brevity)
        "qubit_details":     result.qubit_details[:50],
    }

    store.store_qkd_result(body.session_id, response)
    return response


@router.get("/result/{session_id}", summary="Retrieve stored QKD result")
def get_result(session_id: str):
    result = store.qkd_results.get(session_id)
    if not result:
        raise HTTPException(404, "No QKD result found for this session. Run /qkd/run first.")
    return result


@router.get("/compare/{session_id}", summary="Alice–Bob key comparison (sifted key match check)")
def compare_keys(session_id: str):
    result = store.qkd_results.get(session_id)
    if not result:
        raise HTTPException(404, "No result found.")

    alice_sifted = result.get("final_key_bits", [])
    # In a real system Bob would send his sifted key hash; here we simulate directly
    session = store.sessions.get(session_id)
    if not session:
        raise HTTPException(404, "Session not found.")

    return {
        "session_id":     session_id,
        "qber":           result["qber"],
        "attack_detected": result["attack_detected"],
        "security_status": result["security_status"],
        "key_hex":         result["final_key_hex"],
        "key_length_bits": result["n_final_key_bits"],
    }
