"""Estimate every candidate lever in a causal graph, and test the graph against the data.

The graph decides, not a human and not an LLM:
  * pgmpy reads the dagitty file and computes the backdoor adjustment set
    for each treatment (what to control for);
  * pgmpy lists every conditional independence the graph implies, and each
    one is tested against the data with a regression.

For each treatment we report three estimates side by side:
  naive     difference in means (what you "see")
  matching  exact matching on the adjustment set (effect on the treated)
  ipw       inverse probability weighting (average effect, what you "do")
plus "extra per 100": how many more diners per 100 would become regulars if
everyone who does not do X yet started doing it.

Run:  python analyze.py --dag dags/restaurant.dagitty --data data/restaurant_diners.csv
"""

from __future__ import annotations

import argparse
import warnings
from dataclasses import dataclass

warnings.filterwarnings("ignore", category=FutureWarning)  # pgmpy deprecation notices

import numpy as np
import pandas as pd
import statsmodels.api as sm
from pgmpy.base import DAG
from pgmpy.inference import CausalInference
from sklearn.linear_model import LogisticRegression
from statsmodels.stats.multitest import multipletests

def load_dag(path: str) -> DAG:
    with open(path) as f:
        return DAG.from_dagitty(f.read())


def adjustment_set(dag: DAG, treatment: str, outcome: str) -> list[str]:
    """Minimal backdoor adjustment set, computed by pgmpy from the graph."""
    z = CausalInference(dag).get_minimal_adjustment_set(treatment, outcome)
    if z is None:
        raise ValueError(f"No backdoor adjustment set for {treatment} -> {outcome}")
    return sorted(z)


def propensity(df: pd.DataFrame, treatment: str, z: list[str]) -> np.ndarray:
    """P(treatment = 1 | z). Cell means when z is all binary, else logistic regression."""
    t = df[treatment]
    if not z:
        p = np.full(len(df), t.mean())
    elif all(set(df[c].unique()) <= {0, 1} for c in z):
        p = df.groupby(z)[treatment].transform("mean").to_numpy()
    else:
        p = LogisticRegression(max_iter=1000).fit(df[z], t).predict_proba(df[z])[:, 1]
    return np.clip(p, 1e-3, 1 - 1e-3)


@dataclass
class Effect:
    treatment: str
    adjust_for: list[str]
    naive: float
    matching: float
    ipw: float
    ipw_p: float
    extra_per_100: float
    share_already: float


def estimate(df: pd.DataFrame, dag: DAG, treatment: str, outcome: str) -> Effect:
    z = adjustment_set(dag, treatment, outcome)
    t, y = df[treatment].to_numpy(), df[outcome].to_numpy()

    naive = y[t == 1].mean() - y[t == 0].mean()

    # Exact matching: compare treated and untreated diners within each cell of z.
    if z:
        diffs, weights = [], []
        for _, cell in df.groupby(z):
            tc, yc = cell[treatment], cell[outcome]
            if tc.nunique() == 2:
                diffs.append(yc[tc == 1].mean() - yc[tc == 0].mean())
                weights.append((tc == 1).sum())
        matching = float(np.average(diffs, weights=weights))
    else:
        matching = naive

    # IPW: weighted regression of y on t, robust standard errors.
    p = propensity(df, treatment, z)
    w = np.where(t == 1, 1 / p, 1 / (1 - p))
    fit = sm.WLS(y, sm.add_constant(t.astype(float)), weights=w).fit(cov_type="HC1")

    # "If everyone who doesn't do X yet started": weighted mean under do(X=1) vs today.
    y_do1 = np.sum(t * y / p) / np.sum(t / p)
    extra = (y_do1 - y.mean()) * 100

    return Effect(treatment, z, naive, matching, float(fit.params[1]),
                  float(fit.pvalues[1]), extra, t.mean())


def estimate_all(df: pd.DataFrame, dag: DAG, outcome: str) -> pd.DataFrame:
    rows = [estimate(df, dag, x, outcome).__dict__
            for x in nx_topological(dag) if x != outcome]
    out = pd.DataFrame(rows)
    out["bh_significant"] = multipletests(out["ipw_p"], method="fdr_bh")[0]
    return out


def nx_topological(dag: DAG) -> list[str]:
    import networkx as nx
    return list(nx.topological_sort(dag))


def check_implications(df: pd.DataFrame, dag: DAG, alpha: float = 0.01) -> pd.DataFrame:
    """Test every local independence the graph implies: a _||_ b | parents(a).

    Each is a regression a ~ b + parents(a). If b still predicts a, the graph
    is missing something (an arrow, a confounder, or a variable measured at the
    wrong time).
    """
    rows, seen = [], set()
    for a in nx_topological(dag):
        for ind in dag.local_independencies([a]).get_assertions():
            given = sorted(ind.event3)
            for b in sorted(ind.event2):
                key = (frozenset((a, b)), tuple(given))
                if key in seen:
                    continue
                seen.add(key)
                X = sm.add_constant(df[[b] + given].astype(float))
                fit = sm.OLS(df[a].astype(float), X).fit(cov_type="HC1")
                rows.append({
                    "implies": f"{a} _||_ {b}" + (f" | {', '.join(given)}" if given else ""),
                    "coef": fit.params[b], "p_value": fit.pvalues[b],
                    "holds": fit.pvalues[b] >= alpha,
                })
    return pd.DataFrame(rows)


def report(df: pd.DataFrame, dag: DAG, outcome: str) -> str:
    eff = estimate_all(df, dag, outcome)
    tests = check_implications(df, dag)
    lines = ["## Effects on " + outcome + " (percentage points)", "",
             "| lever | adjust for | naive | matching | IPW | p | BH | extra per 100 | already do it |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in eff.itertuples():
        lines.append(
            f"| {r.treatment} | {', '.join(r.adjust_for) or '(nothing)'} | {r.naive*100:+.1f} "
            f"| {r.matching*100:+.1f} | {r.ipw*100:+.1f} | {r.ipw_p:.1e} "
            f"| {'yes' if r.bh_significant else 'no'} | {r.extra_per_100:+.0f} | {r.share_already:.0%} |")
    failed = tests[~tests["holds"]]
    lines += ["", f"## Graph check: {len(tests) - len(failed)} of {len(tests)} implied independencies hold", ""]
    for r in failed.itertuples():
        lines.append(f"- FAILS: {r.implies} (coef {r.coef:+.3f}, p {r.p_value:.1e})")
    if failed.empty:
        lines.append("- All hold. The data does not contradict the graph.")
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dag", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--outcome", default="regular_in_month_3")
    args = ap.parse_args()
    print(report(pd.read_csv(args.data), load_dag(args.dag), args.outcome))
