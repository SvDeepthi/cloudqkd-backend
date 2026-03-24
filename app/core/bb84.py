"""
BB84 Quantum Key Distribution Protocol Simulation

Alice prepares qubits in random bases, Bob measures in random bases.
If Eve intercepts, she disturbs qubit states → increased QBER (Quantum Bit Error Rate).
"""

import random
import math
from typing import Optional
from dataclasses import dataclass, field


# Qubit bases and states
RECTILINEAR = "+"     # Basis: {|0⟩, |1⟩}
DIAGONAL    = "x"     # Basis: {|+⟩, |-⟩}
BASES = [RECTILINEAR, DIAGONAL]

# Bit values per basis
STATES = {
    RECTILINEAR: {0: "|0⟩", 1: "|1⟩"},
    DIAGONAL:    {0: "|+⟩", 1: "|-⟩"},
}


@dataclass
class Qubit:
    bit:   int   # 0 or 1 (Alice's bit)
    basis: str   # "+" or "x" (Alice's preparation basis)
    state: str   # quantum state label e.g. "|0⟩"


@dataclass
class MeasuredQubit:
    qubit:          Qubit
    bob_basis:      str
    bob_bit:        int
    basis_match:    bool   # Alice basis == Bob basis?
    eve_intercepted: bool
    eve_basis:      Optional[str]
    eve_bit:        Optional[int]
    error_introduced: bool  # Eve caused a flip


@dataclass
class QKDResult:
    raw_alice_bits:     list[int]
    raw_bob_bits:       list[int]
    alice_bases:        list[str]
    bob_bases:          list[str]
    sifted_alice_key:   list[int]
    sifted_bob_key:     list[int]
    sifted_indices:     list[int]
    final_key:          list[int]
    qber:               float       # Quantum Bit Error Rate (0.0 – 1.0)
    attack_detected:    bool
    eve_present:        bool
    n_qubits:           int
    n_sifted:           int
    n_final_key_bits:   int
    qubit_details:      list[dict]


def generate_qubits(n: int) -> list[Qubit]:
    """Alice generates n random qubits."""
    qubits = []
    for _ in range(n):
        bit   = random.randint(0, 1)
        basis = random.choice(BASES)
        state = STATES[basis][bit]
        qubits.append(Qubit(bit=bit, basis=basis, state=state))
    return qubits


def eve_intercept(qubit: Qubit) -> tuple[str, int, bool]:
    """
    Eve randomly picks a basis and measures the qubit.
    If her basis differs from Alice's, she re-prepares with a random bit in her basis,
    introducing ~25% error in the final key.
    Returns: (eve_basis, eve_bit, error_introduced)
    """
    eve_basis = random.choice(BASES)
    if eve_basis == qubit.basis:
        # Correct basis: Eve reads Alice's bit, no disturbance
        eve_bit = qubit.bit
        return eve_basis, eve_bit, False
    else:
        # Wrong basis: random outcome, 50% chance of disturbing the qubit
        eve_bit = random.randint(0, 1)
        return eve_basis, eve_bit, True


def bob_measure(qubit: Qubit, eve_intercepted: bool, eve_basis: Optional[str],
                eve_bit: Optional[int]) -> tuple[int, bool]:
    """
    Bob measures the qubit.
    - If no Eve: correct measurement when basis matches Alice's.
    - If Eve: Bob measures Eve's re-prepared qubit.
      If Eve had wrong basis, Bob gets a random bit regardless of his basis.
    Returns: (bob_bit, error_introduced_by_eve)
    """
    bob_basis = random.choice(BASES)

    if not eve_intercepted:
        if bob_basis == qubit.basis:
            return bob_basis, qubit.bit, False
        else:
            return bob_basis, random.randint(0, 1), False

    # Eve intercepted
    if bob_basis == eve_basis:
        # Bob and Eve used same basis → Bob gets Eve's bit (which may differ from Alice's)
        error = (eve_bit != qubit.bit) if eve_basis == qubit.basis else False
        return bob_basis, eve_bit, error
    else:
        # Bob uses different basis from Eve → random bit
        bob_bit = random.randint(0, 1)
        error   = (bob_bit != qubit.bit)
        return bob_basis, bob_bit, error


def run_bb84(
    n_qubits: int = 100,
    eve_present: bool = False,
    eve_intercept_rate: float = 1.0,  # fraction of qubits Eve intercepts
    check_fraction: float = 0.5,       # fraction of sifted key used for QBER check
) -> QKDResult:
    """
    Full BB84 simulation.
    1. Alice prepares qubits.
    2. (Optional) Eve intercepts some qubits.
    3. Bob measures.
    4. Basis sifting (keep only matching bases).
    5. QBER estimation on check_fraction of sifted key.
    6. Remainder becomes the final shared key.
    """
    qubits = generate_qubits(n_qubits)

    measured: list[MeasuredQubit] = []

    for q in qubits:
        intercepted = False
        eve_b = eve_bi = None
        err_introduced = False

        if eve_present and random.random() < eve_intercept_rate:
            intercepted = True
            eve_b, eve_bi, _ = eve_intercept(q)

        bob_basis, bob_bit, err_introduced = bob_measure(q, intercepted, eve_b, eve_bi)
        basis_match = (bob_basis == q.basis)

        measured.append(MeasuredQubit(
            qubit=q,
            bob_basis=bob_basis,
            bob_bit=bob_bit,
            basis_match=basis_match,
            eve_intercepted=intercepted,
            eve_basis=eve_b,
            eve_bit=eve_bi,
            error_introduced=err_introduced,
        ))

    # Sifting
    sifted_indices   = [i for i, m in enumerate(measured) if m.basis_match]
    sifted_alice_key = [measured[i].qubit.bit   for i in sifted_indices]
    sifted_bob_key   = [measured[i].bob_bit     for i in sifted_indices]

    # QBER check
    n_check = max(1, int(len(sifted_indices) * check_fraction))
    check_idx = random.sample(range(len(sifted_indices)), min(n_check, len(sifted_indices)))
    errors = sum(1 for i in check_idx if sifted_alice_key[i] != sifted_bob_key[i])
    qber   = errors / len(check_idx) if check_idx else 0.0

    # Final key (bits NOT used for QBER check)
    key_idx    = [i for i in range(len(sifted_indices)) if i not in check_idx]
    final_key  = [sifted_alice_key[i] for i in key_idx]

    # Attack detection threshold: QBER > 11% → Eve likely present (theoretical: 25%)
    QBER_THRESHOLD = 0.11
    attack_detected = qber > QBER_THRESHOLD

    # Per-qubit detail for frontend visualisation
    qubit_details = []
    for i, m in enumerate(measured):
        qubit_details.append({
            "index":           i,
            "alice_bit":       m.qubit.bit,
            "alice_basis":     m.qubit.basis,
            "alice_state":     m.qubit.state,
            "eve_intercepted": m.eve_intercepted,
            "eve_basis":       m.eve_basis,
            "eve_bit":         m.eve_bit,
            "bob_basis":       m.bob_basis,
            "bob_bit":         m.bob_bit,
            "basis_match":     m.basis_match,
            "in_sifted_key":   m.basis_match,
            "error":           m.qubit.bit != m.bob_bit if m.basis_match else None,
        })

    return QKDResult(
        raw_alice_bits=    [m.qubit.bit  for m in measured],
        raw_bob_bits=      [m.bob_bit    for m in measured],
        alice_bases=       [m.qubit.basis for m in measured],
        bob_bases=         [m.bob_basis   for m in measured],
        sifted_alice_key=  sifted_alice_key,
        sifted_bob_key=    sifted_bob_key,
        sifted_indices=    sifted_indices,
        final_key=         final_key,
        qber=              round(qber, 4),
        attack_detected=   attack_detected,
        eve_present=       eve_present,
        n_qubits=          n_qubits,
        n_sifted=          len(sifted_indices),
        n_final_key_bits=  len(final_key),
        qubit_details=     qubit_details,
    )


def key_to_hex(bits: list[int]) -> str:
    """Convert a list of bits to a hex string."""
    if not bits:
        return ""
    # Pad to multiple of 4
    padded = bits + [0] * ((-len(bits)) % 4)
    hex_str = ""
    for i in range(0, len(padded), 4):
        nibble = padded[i]*8 + padded[i+1]*4 + padded[i+2]*2 + padded[i+3]
        hex_str += format(nibble, "x")
    return hex_str
