from fastapi import APIRouter, HTTPException
from app.models.schemas import AttackSimRequest
from app.core import store, bb84

router = APIRouter()


@router.post("/simulate", summary="Simulate Eve's intercept-resend attack with custom rate")
def simulate_attack(body: AttackSimRequest):
    """
    Runs a fresh BB84 simulation with Eve active at a given interception rate.
    Returns qubit-level detail perfect for real-time attack visualisation.
    """
    session = store.sessions.get(body.session_id)
    if not session:
        raise HTTPException(404, "Session not found.")

    result = bb84.run_bb84(
        n_qubits=session["n_qubits"],
        eve_present=True,
        eve_intercept_rate=body.eve_rate,
    )

    intercepted_qubits = [q for q in result.qubit_details if q["eve_intercepted"]]
    error_qubits       = [q for q in result.qubit_details if q.get("error") is True]

    return {
        "session_id":          body.session_id,
        "eve_intercept_rate":  body.eve_rate,
        "n_qubits":            result.n_qubits,
        "n_intercepted":       len(intercepted_qubits),
        "n_errors_introduced": len(error_qubits),
        "qber":                result.qber,
        "qber_percent":        round(result.qber * 100, 2),
        "attack_detected":     result.attack_detected,
        "detection_threshold_pct": 11.0,
        # Visualisation payload
        "qubit_timeline":      result.qubit_details[:100],
        "intercepted_indices": [q["index"] for q in intercepted_qubits],
        "error_indices":       [q["index"] for q in error_qubits],
        "explanation": (
            "Eve intercepted qubits and re-sent them after measuring. "
            "When her basis differed from Alice's, she re-prepared with a random bit, "
            "introducing ~25% errors in the sifted key. "
            f"Measured QBER = {round(result.qber*100,2)}%"
        ),
    }


@router.get("/logs", summary="All detected attack events across all sessions")
def attack_logs():
    return {
        "total_attacks_detected": len(store.attack_logs),
        "logs": store.attack_logs,
    }


@router.get("/stats", summary="Aggregate QBER statistics across all completed sessions")
def attack_stats():
    results = list(store.qkd_results.values())
    if not results:
        return {"message": "No sessions completed yet."}

    qbers     = [r["qber"] for r in results]
    detected  = sum(1 for r in results if r["attack_detected"])
    avg_qber  = sum(qbers) / len(qbers)

    return {
        "total_sessions":    len(results),
        "attacks_detected":  detected,
        "safe_sessions":     len(results) - detected,
        "avg_qber":          round(avg_qber, 4),
        "max_qber":          round(max(qbers), 4),
        "min_qber":          round(min(qbers), 4),
    }


@router.get("/qber-chart/{session_id}", summary="QBER data formatted for charting libraries")
def qber_chart(session_id: str):
    """
    Returns per-qubit error positions in a format ready for Chart.js / D3.js.
    """
    result = store.qkd_results.get(session_id)
    if not result:
        raise HTTPException(404, "No result for this session.")

    details = result.get("qubit_details", [])
    sifted  = [q for q in details if q["basis_match"]]

    chart_data = {
        "labels":          [q["index"] for q in sifted],
        "alice_bits":      [q["alice_bit"] for q in sifted],
        "bob_bits":        [q["bob_bit"]   for q in sifted],
        "errors":          [1 if q.get("error") else 0 for q in sifted],
        "eve_intercepted": [1 if q["eve_intercepted"] else 0 for q in sifted],
        "qber":            result["qber"],
        "attack_detected": result["attack_detected"],
    }
    return chart_data
