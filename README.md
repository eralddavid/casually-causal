# Casually Causal: Using LLMs to Build Consensus, Not Analysis

Companion repository for a PyCon DE & PyData 2027 talk proposal.

Analysis is rarely the bottleneck in a data team. Agreement is: getting a product manager, a marketer and a finance lead to agree on how the business works, and to trust the answer when it disagrees with them. Data is a socio-technical system.

This repository shows one way to point an LLM at that bottleneck. Each stakeholder states their beliefs in plain language (*"loyalty members come back more often"*), and an LLM agent turns every sentence into an arrow in one shared Pearl-style causal graph (DAG), asks clarifying questions, and shows where people disagree. Then **the graph, not the LLM, decides what to control for**, and **the data checks whether the graph is right**.

Everything here runs on a made-up neighbourhood restaurant with synthetic diners, so every true effect is known.

## The restaurant

A restaurant wants more first-time diners to become regulars. For each new diner we know their first month and whether they still come back in month 3.

```mermaid
flowchart LR
  L["loyalty_member"]
  N["lives_nearby"]
  V["visit_days_3plus"]
  D["tried_many_dishes"]
  G["group_booking_month_1"]
  R["regular_in_month_3"]
  L --> V
  N --> V
  V --> D
  N --> D
  V --> G
  N --> G
  L --> R
  N --> R
  V --> R
  D --> R
```

| variable | meaning |
|---|---|
| `loyalty_member` | signed up for the loyalty card on the first visit |
| `lives_nearby` | lives within walking distance |
| `visit_days_3plus` | came on 3 or more separate days in the first month |
| `tried_many_dishes` | ordered 5 or more different dishes in the first month |
| `group_booking_month_1` | booked a table for 6+ people in the first month |
| `regular_in_month_3` | still visiting in month 3 (the outcome) |

## The fake lever

"Diners who make a group booking become regulars" sounds like a great lever: push group bookings! But the group booking is measured *inside* the first month, and diners who visit often simply have more chances to make one. Its true effect is zero.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python fake_lever_demo.py
```

| | group booking effect | implied independencies holding |
|---|---|---|
| Wrong graph (group booking drawn as a diner trait) | **+14 points**, p < 0.001 | 3 of 5: `loyalty_member _||_ group_booking_month_1` fails |
| Fixed graph (group booking caused by visits) | **+0.1 points**, p = 0.94 | 6 of 6 |
| Truth | 0 | |

The failed independence test is the clue: if group booking were a trait of the diner, it should be unrelated to joining the loyalty programme. The data says it is not.

## The workflow

1. **Stakeholders** say what they believe in plain language ("people who live nearby come more often").
2. **An LLM agent** turns each sentence into an arrow in a dagitty file and a Mermaid picture, and asks what a careful analyst would ask: *measured when? which column? what counts as "often"?* See [`AGENTS.md`](AGENTS.md) and [`prompts/business_to_dag.md`](prompts/business_to_dag.md).
3. **The graph decides**: [pgmpy](https://github.com/pgmpy/pgmpy) computes the backdoor adjustment set for every lever. Nobody, human or LLM, picks confounders by hand.
4. **Three estimates side by side**: naive difference, exact matching and inverse probability weighting ([statsmodels](https://www.statsmodels.org/)), plus "extra regulars per 100 if everyone else started doing it", corrected for multiple testing.
5. **The data checks the graph**: every conditional independence the graph implies is tested with a regression. A failure means a missing arrow, a missing confounder, or a variable measured at the wrong time.

Run the full report on any graph:

```bash
python simulate.py --out data/restaurant_diners.csv
python analyze.py --dag dags/restaurant.dagitty --data data/restaurant_diners.csv
```

## Try it with an audience

Ask the room: *"What else makes a diner come back?"* Someone says "the weather", "a friend who already goes there", "the waiter remembered their name". Ask the agent to add it as a node, say which existing variables it affects, and re-run. Watch which adjustment sets change.

## Files

| file | what it does |
|---|---|
| `dags/restaurant.dagitty` | the fixed graph |
| `dags/restaurant_wrong.dagitty` | the graph with the fake lever |
| `simulate.py` | synthetic diners generated from the fixed graph, with true effects |
| `analyze.py` | adjustment sets (pgmpy), naive / matching / IPW estimates, independence tests |
| `fake_lever_demo.py` | the wrong graph, the failed test, the fix |
| `AGENTS.md` | rules for any LLM coding agent working on a causal graph |
| `prompts/business_to_dag.md` | prompt for turning business sentences into a DAG |

## References

- Judea Pearl and Dana Mackenzie, *The Book of Why* (2018)
- Andrew Heiss, [Causal inference tutorials](https://www.andrewheiss.com/) (dagitty, MatchIt, WeightIt in R)
- [dagitty](https://www.dagitty.net/) for drawing and checking graphs in the browser
- [pgmpy](https://github.com/pgmpy/pgmpy), [DoWhy](https://github.com/py-why/dowhy) for causal inference in Python

MIT licence.
