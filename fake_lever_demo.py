"""The fake lever, end to end.

1. Draw the wrong graph: "group booking in month 1" as a trait of the diner.
   The graph says there is nothing to control for, and the lever looks great.
2. The data disagrees: an independence the wrong graph implies fails.
3. Fix the graph (group bookings are caused by visiting often) and the lever
   disappears, while the real levers are recovered.

Run:  python fake_lever_demo.py
"""

from analyze import check_implications, estimate, load_dag
from simulate import OUTCOME, simulate, true_effects

LEVER = "group_booking_month_1"

df = simulate(n=10_000, seed=7)
truth = true_effects()

for label, path in [("WRONG graph", "dags/restaurant_wrong.dagitty"),
                    ("FIXED graph", "dags/restaurant.dagitty")]:
    dag = load_dag(path)
    e = estimate(df, dag, LEVER, OUTCOME)
    tests = check_implications(df, dag)
    failed = tests[~tests["holds"]]
    print(f"\n=== {label} ===")
    print(f"{LEVER}: IPW {e.ipw * 100:+.1f} pts (p {e.ipw_p:.1e}), "
          f"adjusting for {e.adjust_for or 'nothing'}; true effect {truth[LEVER] * 100:+.1f}")
    print(f"Implied independencies holding: {len(tests) - len(failed)} of {len(tests)}")
    for r in failed.itertuples():
        print(f"  FAILS: {r.implies} (p {r.p_value:.1e})")

dag = load_dag("dags/restaurant.dagitty")
print("\n=== Real levers, fixed graph (IPW vs truth, pts) ===")
for x in ["loyalty_member", "lives_nearby", "visit_days_3plus", "tried_many_dishes"]:
    e = estimate(df, dag, x, OUTCOME)
    print(f"  {x:22s} {e.ipw * 100:+5.1f}   truth {truth[x] * 100:+5.1f}")
