# CloudQKD Backend

> Multi-User Secure Quantum Key Exchange with Attack Visualization  
> Team Spark — QSDC Hackathon

---

## What This Is

A **FastAPI** backend that simulates the **BB84 Quantum Key Distribution (QKD) protocol** between multiple users, with real-time eavesdropping (Eve) detection via QBER analysis.

---

## Architecture

```
cloudqkd/
├── app/
│   ├── main.py              # FastAPI app, CORS, router registration
│   ├── core/
│   │   ├── bb84.py          # BB84 protocol engine (pure Python, no quantum SDK needed)
│   │   └── store.py         # In-memory user/session/result store
│   ├── models/
│   │   └── schemas.py       # Pydantic request/response models
│   └── routes/
│       ├── users.py         # POST/GET /api/users
│       ├── sessions.py      # POST/GET /api/sessions
│       ├── qkd.py           # POST /api/qkd/run  GET /api/qkd/result/{id}
│       └── attacks.py       # POST /api/attacks/simulate  GET /api/attacks/logs
├── tests/
│   └── test_bb84.py
├── requirements.txt
└── README.md
```

---

## Quick Start

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Swagger UI: http://localhost:8000/docs  
ReDoc:       http://localhost:8000/redoc

---

## API Flow

### 1. Register Alice and Bob

```http
POST /api/users/
{"username": "alice"}

POST /api/users/
{"username": "bob"}
```

### 2. Create a Session (with or without Eve)

```http
POST /api/sessions/
{
  "alice_id": "<alice_user_id>",
  "bob_id":   "<bob_user_id>",
  "n_qubits": 200,
  "eve_enabled": false
}
```

### 3. Run BB84 Key Exchange

```http
POST /api/qkd/run
{"session_id": "<session_id>"}
```

**Response includes:**
- `final_key_bits` and `final_key_hex` — shared secret key
- `qber` — Quantum Bit Error Rate
- `attack_detected` — true if QBER > 11%
- `security_status` — "SECURE ✅" or "COMPROMISED ⚠️"
- `qubit_details` — per-qubit state for visualisation

### 4. Simulate an Attack

```http
POST /api/attacks/simulate
{"session_id": "<id>", "eve_rate": 1.0}
```

Returns `qubit_timeline`, `intercepted_indices`, `error_indices` — ready for Chart.js / D3.js.

### 5. Attack Statistics

```http
GET /api/attacks/stats
GET /api/attacks/logs
GET /api/attacks/qber-chart/{session_id}
```

---

## BB84 Protocol Explained

| Step | What Happens |
|------|-------------|
| 1. Alice prepares | Random bits, random bases (+ or x) |
| 2. Eve intercepts (optional) | Measures with random basis, re-sends → disturbs qubits |
| 3. Bob measures | Random basis |
| 4. Basis sifting | Keep only matching-basis bits (~50% remain) |
| 5. QBER check | Sample sifted key to estimate error rate |
| 6. Decision | QBER > 11% → Eve detected → abort |
| 7. Final key | Remaining sifted bits = shared secret |

**Without Eve:** QBER ≈ 0%  
**With Eve (100% intercept):** QBER ≈ 25%

---

## Key Design Decisions

- **No quantum SDK required** — pure Python simulation (NumPy-free) keeps the hackathon setup simple
- **In-memory store** — swap `app/core/store.py` with SQLAlchemy for production
- **QBER threshold = 11%** — conservative threshold (theoretical is 25% for full intercept)
- **eve_rate parameter** — partial interception (e.g. 0.3) gives intermediate QBER values, great for visualisation

---

## Running Tests

```bash
pytest tests/test_bb84.py -v
```

---

## Frontend Integration Notes

The `/api/attacks/qber-chart/{session_id}` endpoint returns data shaped for **Chart.js**:

```json
{
  "labels": [0, 1, 2, ...],
  "alice_bits": [1, 0, 1, ...],
  "bob_bits":   [1, 0, 0, ...],
  "errors":     [0, 0, 1, ...],
  "eve_intercepted": [0, 1, 0, ...]
}
```

And `/api/attacks/simulate` returns `qubit_timeline` with full qubit state per position — ideal for animated step-through visualizations.
