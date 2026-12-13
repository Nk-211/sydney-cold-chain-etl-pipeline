"""Quantum experiment: which 3 trucks should go to the workshop first?

The choice is written as a QUBO (one yes/no variable per truck) and solved with
QAOA, a quantum algorithm, on a simulator written in NumPy. No quantum hardware
is used. The same question is also solved the ordinary way, to compare honestly.

Assumption: fixing a truck's cooling would have saved the cargo it put at risk.
Run run_analytics.py first.
"""
import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

ROOT = Path(__file__).resolve().parent
SLOTS = 3


def costs(value: np.ndarray, penalty: float):
    """Cost of every possible choice: lower is better."""
    n = len(value)
    bits = (np.arange(2 ** n)[:, None] >> np.arange(n)) & 1
    return bits, -(bits @ value) + penalty * (bits.sum(axis=1) - SLOTS) ** 2


def qaoa_state(angles: np.ndarray, cost: np.ndarray, n: int) -> np.ndarray:
    """Simulate the circuit: start in all choices at once, then alternate
    a cost step (phase) and a mixing step (RX rotation on every qubit)."""
    state = np.full(2 ** n, 2 ** (-n / 2), dtype=complex)
    layers = len(angles) // 2
    for gamma, beta in zip(angles[:layers], angles[layers:]):
        state *= np.exp(-1j * gamma * cost)
        for q in range(n):
            pairs = state.reshape(-1, 2, 2 ** q)
            a, b = pairs[:, 0, :].copy(), pairs[:, 1, :].copy()
            pairs[:, 0, :] = np.cos(beta) * a - 1j * np.sin(beta) * b
            pairs[:, 1, :] = -1j * np.sin(beta) * a + np.cos(beta) * b
    return state


def optimise(cost, n, layers, starts, seed=0):
    """Tune the circuit angles from several random starts and keep the best."""
    rng = np.random.default_rng(seed)

    def expected(angles):
        return float(np.abs(qaoa_state(angles, cost, n)) ** 2 @ cost)

    runs = [minimize(expected, rng.uniform(0, np.pi / 2, 2 * layers), method="COBYLA",
                     options={"maxiter": 600}) for _ in range(starts)]
    return min(runs, key=lambda r: r.fun).x


def main():
    trucks = pd.read_csv(ROOT / "results" / "trucks.csv").sort_values("truck_id")
    names = trucks.truck_id.tolist()
    money = trucks.cargo_at_risk_aud.to_numpy(float)
    n = len(names)
    value = money / money.max()  # scale so the angles behave well
    bits, cost = costs(value, penalty=1.0)

    # Ordinary ways to solve it
    best = max(itertools.combinations(range(n), SLOTS), key=lambda c: money[list(c)].sum())
    best_index = sum(1 << i for i in best)
    assert best_index == int(np.argmin(cost)), "penalty is too weak for this data"

    rows = []
    for layers in (1, 2, 3, 4):
        angles = optimise(cost, n, layers, starts=12)
        prob = np.abs(qaoa_state(angles, cost, n)) ** 2
        rows.append({"layers": layers,
                     "chance_of_best_pct": round(100 * float(prob[best_index]), 1),
                     "chance_of_valid_choice_pct": round(100 * float(prob[bits.sum(axis=1) == SLOTS].sum()), 1),
                     "best_is_most_likely": bool(np.argmax(prob) == best_index)})
    out = {
        "chosen_trucks": [names[i] for i in best],
        "cargo_at_risk_covered_aud": round(float(money[list(best)].sum())),
        "share_of_all_cargo_at_risk_pct": round(100 * float(money[list(best)].sum() / money.sum()), 1),
        "choices_possible": 2 ** n,
        "random_guess_chance_of_best_pct": round(100 / 2 ** n, 2),
        "qaoa": rows,
    }
    (ROOT / "results" / "quantum.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
