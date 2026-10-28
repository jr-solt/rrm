"""The DAG port of July's condensation must reproduce the Matula oracle's
trajectories exactly, including the freeze times July reported."""
import sys
from pathlib import Path

import pytest

from rrm.legacy import condense_step
from rrm.store import Store, from_matula, to_matula

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reference"))
oracle = pytest.importorskip("matula_oracle")
from sympy import prime  # noqa: E402

oracle.PRIME_CAP = 6_000_000


def primorial(k):
    n = 1
    for i in range(1, k + 1):
        n *= int(prime(i))
    return n


@pytest.mark.parametrize("k,freeze_at", [(8, 2), (14, 2), (20, 4)])
def test_condensation_matches_oracle_and_freezes(k, freeze_at):
    s = Store()
    key = lambda i: to_matula(s, i)   # oracle's order, injected (validation only)
    n = primorial(k)
    i = from_matula(s, n)
    L0 = s.leaves(i)
    for t in range(12):
        n_next = oracle.rewrite(n, 1, False)
        i_next = condense_step(s, i, key, 1, False)
        assert to_matula(s, i_next) == n_next, f"diverged at t={t}"
        assert s.leaves(i_next) == L0                 # leaves conserved
        if n_next == n:
            assert t == freeze_at
            return
        n, i = n_next, i_next
    pytest.fail("did not freeze")


def test_self_pairs_match_oracle_before_wall():
    s = Store()
    key = lambda i: to_matula(s, i)
    n = primorial(8)
    i = from_matula(s, n)
    for t in range(4):                                 # July hit the wall at t=5
        n = oracle.rewrite(n, 1, True)
        i = condense_step(s, i, key, 1, True)
        assert to_matula(s, i) == n
