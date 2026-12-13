import numpy as np
import pandas as pd

from etl_pipeline import to_celsius
from quantum_maintenance import costs, qaoa_state


def test_fahrenheit_is_converted_and_unknown_unit_is_not_guessed():
    out = to_celsius(pd.Series(["41", "3.2", "7"]), pd.Series(["°F", "C", "K"]))
    assert out.iloc[0] == 5.0 and out.iloc[1] == 3.2 and np.isnan(out.iloc[2])


def test_best_choice_takes_the_three_largest_values():
    _, cost = costs(np.array([0.1, 0.9, 0.2, 0.8, 0.7]), penalty=1.0)
    assert int(np.argmin(cost)) == (1 << 1) | (1 << 3) | (1 << 4)


def test_quantum_state_probabilities_sum_to_one():
    _, cost = costs(np.array([0.2, 0.5, 0.9, 0.4]), penalty=1.0)
    state = qaoa_state(np.array([0.7, 0.3]), cost, 4)
    assert np.isclose(np.sum(np.abs(state) ** 2), 1.0)
