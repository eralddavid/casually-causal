"""Synthetic diners for a neighbourhood restaurant, with known true effects.

Story: a restaurant wants more new diners to become regulars. For every diner
who visited for the first time, we record their first month and whether they
are still coming back in month 3.

The data is generated from the causal graph in dags/restaurant.dagitty, so the
true effect of every variable is known and the analysis can be checked.

The trap: group_booking_month_1 ("booked a table for 6+ in their first month")
is measured inside the same month as the visits. Diners who come often simply
have more chances to make a group booking, so it looks like a retention lever.
Its true effect on becoming a regular is exactly zero.

Run:  python simulate.py --n 10000 --out data/restaurant_diners.csv
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

OUTCOME = "regular_in_month_3"


def simulate(n: int = 10_000, seed: int = 7, do: dict | None = None) -> pd.DataFrame:
    """Draw n diners. `do` forces variables to a value, e.g. {"visit_days_3plus": 1}.

    All random numbers are drawn up front, so simulate(seed=s) and
    simulate(seed=s, do=...) describe the same diners in two worlds.
    """
    do = do or {}
    rng = np.random.default_rng(seed)
    u = rng.random((n, 6))

    def pick(name, natural):
        return np.full(n, do[name], dtype=int) if name in do else natural.astype(int)

    loyalty = pick("loyalty_member", u[:, 0] < 0.45)
    nearby = pick("lives_nearby", u[:, 1] < 0.30)

    p_visits = 1 / (1 + np.exp(-(-0.8 + 1.2 * loyalty + 0.6 * nearby)))
    visits = pick("visit_days_3plus", u[:, 2] < p_visits)

    p_dishes = 0.10 + 0.30 * visits + 0.10 * nearby
    dishes = pick("tried_many_dishes", u[:, 3] < p_dishes)

    p_group = 0.05 + 0.40 * visits + 0.05 * nearby
    group = pick("group_booking_month_1", u[:, 4] < p_group)

    p_regular = 0.15 + 0.20 * loyalty + 0.05 * nearby + 0.15 * visits + 0.10 * dishes
    regular = (u[:, 5] < p_regular).astype(int)

    return pd.DataFrame(
        {
            "loyalty_member": loyalty,
            "lives_nearby": nearby,
            "visit_days_3plus": visits,
            "tried_many_dishes": dishes,
            "group_booking_month_1": group,
            OUTCOME: regular,
        }
    )


def true_effects(n: int = 200_000, seed: int = 0) -> dict[str, float]:
    """True total effect of each variable: P(regular | do(X=1)) - P(regular | do(X=0))."""
    out = {}
    for x in ["loyalty_member", "lives_nearby", "visit_days_3plus",
              "tried_many_dishes", "group_booking_month_1"]:
        y1 = simulate(n, seed, {x: 1})[OUTCOME].mean()
        y0 = simulate(n, seed, {x: 0})[OUTCOME].mean()
        out[x] = y1 - y0
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--n", type=int, default=10_000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default="data/restaurant_diners.csv")
    args = ap.parse_args()
    simulate(args.n, args.seed).to_csv(args.out, index=False)
    print(f"Wrote {args.n} diners to {args.out}")
    print("True effects (percentage points):")
    for k, v in true_effects().items():
        print(f"  {k:24s} {v * 100:+.1f}")
