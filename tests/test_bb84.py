"""
Quick smoke tests — run with: pytest tests/test_bb84.py -v
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.core.bb84 import run_bb84, key_to_hex


def test_no_eve_low_qber():
    result = run_bb84(n_qubits=500, eve_present=False)
    assert result.qber < 0.05, f"Expected low QBER without Eve, got {result.qber}"
    assert result.attack_detected is False


def test_with_eve_high_qber():
    # With full interception, QBER should be ~25%
    qbers = [run_bb84(200, True, 1.0).qber for _ in range(10)]
    avg = sum(qbers) / len(qbers)
    assert avg > 0.10, f"Expected QBER > 0.10 with Eve, got avg={avg}"


def test_sifting_roughly_half():
    result = run_bb84(n_qubits=1000, eve_present=False)
    ratio = result.n_sifted / result.n_qubits
    assert 0.3 < ratio < 0.7, f"Sifting ratio out of range: {ratio}"


def test_final_key_shorter_than_sifted():
    result = run_bb84(n_qubits=200)
    assert result.n_final_key_bits < result.n_sifted


def test_key_to_hex():
    bits = [1, 0, 1, 1, 0, 0, 1, 0]
    h = key_to_hex(bits)
    assert len(h) == 2
    assert h == "b2"


def test_qubit_details_count():
    result = run_bb84(n_qubits=100)
    assert len(result.qubit_details) == 100


def test_partial_eve():
    result = run_bb84(n_qubits=500, eve_present=True, eve_intercept_rate=0.5)
    n_intercepted = sum(1 for q in result.qubit_details if q["eve_intercepted"])
    # Expect roughly 50% intercepted (±20%)
    assert 0.3 * 500 < n_intercepted < 0.7 * 500
