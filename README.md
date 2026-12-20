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
  G --> R
```

| variable | meaning |
|---|---|
| `loyalty_member` | signed up for the loyalty card on the first visit |
| `lives_nearby` | lives within walking distance |
| `visit_days_3plus` | came on 3 or more separate days in the first month |
| `tried_many_dishes` | ordered 5 or more different dishes in the first month |
| `group_booking_month_1` | booked a table for 6+ people in the first month |
| `regular_in_month_3` | still visiting in month 3 (the outcome) |

## Three people, three beliefs

The restaurant's owner, chef and marketer all want more regulars, and each is sure they know what works:

| who | believes | arrow they add |
|---|---|---|
| Owner | "The loyalty card brings people back." | `loyalty_member -> regular_in_month_3` |
| Chef | "People who try more of the menu fall in love with it." | `tried_many_dishes -> regular_in_month_3` |
| Marketer | "Group bookings turn first-timers into regulars. Let's push them." | `group_booking_month_1 -> regular_in_month_3` |

Arguing about it in a meeting goes nowhere: each has their own numbers and their own interests. Instead, every belief goes into **one shared graph**, the graph says what to control for, and the data gives its verdict (IPW on the synthetic data, with the true effect in brackets):

| belief | verdict |
|---|---|
| Owner: loyalty card | holds, about +26 points (true +25) |
| Chef: trying many dishes | holds, but smaller than the raw numbers suggest: +9 points, not +18 (true +10) |
| Marketer: group bookings | does not hold: +0.1 points (true 0) |

Nobody "won" the meeting. The data settled it, in a picture everyone had already agreed to.

## The marketer's lever: how the data pushes back

"Diners who make a group booking become regulars" sounds like a great lever: push group bookings! But the group booking is measured *inside* the first month, and diners who visit often simply have more chances to make one. Its true effect is zero.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python fake_lever_demo.py
```

| | group booking effect | implied independencies holding |
|---|---|---|
| Wrong graph (group booking drawn as a diner trait) | **+14 points**, p < 0.001 | 3 of 5: `loyalty_member _||_ group_booking_month_1` fails |
| Fixed graph (group booking caused by visits) | **+0.1 points**, p = 0.94 | 4 of 4 |
| Truth | 0 | |

The failed independence test is the clue: if group booking were a trait of the diner, it should be unrelated to joining the loyalty programme. The data says it is not.

## The workflow: who does what

The LLM is not the analyst here. It is the facilitator.

1. **Stakeholders** say what they believe in plain language ("people who live nearby come more often"), and argue about arrows, not numbers.
2. **The LLM agent** turns each sentence into an arrow (a dagitty file and a Mermaid picture), records who proposed it, asks what a careful analyst would ask (*measured when? which column? what counts as "often"?*), reads the graph back in plain sentences, and points out where two people's beliefs conflict. It never takes sides. See [`AGENTS.md`](AGENTS.md) and [`prompts/business_to_dag.md`](prompts/business_to_dag.md).
3. **The graph decides what to control for**: [pgmpy](https://github.com/pgmpy/pgmpy) computes the backdoor adjustment set for every lever. Nobody, human or LLM, picks confounders by hand.
4. **The data is the referee**: naive difference, exact matching and inverse probability weighting ([statsmodels](https://www.statsmodels.org/)) side by side, "extra regulars per 100 if everyone else started doing it", corrected for multiple testing. Every conditional independence the graph implies is tested; a failure means a missing arrow, a missing confounder, or a variable measured at the wrong time.
5. **The result is reported in everyone's language**, next to the belief it tests, so the person who proposed an arrow can see exactly what happened to it.

Run the full report on any graph:

```bash
python simulate.py --out data/restaurant_diners.csv
python analyze.py --dag dags/restaurant.dagitty --data data/restaurant_diners.csv
```

## Try it with an audience

Split the room into owner, chef and marketer. Ask each group: *"What makes a diner come back?"* Someone says "the weather", "a friend who already goes there", "the waiter remembered their name". The agent adds each suggestion to the shared graph, says who proposed it, asks what it would be measured as, and flags where two groups disagree. Re-run and watch which adjustment sets and verdicts change.

## Files

| file | what it does |
|---|---|
| `dags/restaurant.dagitty` | the fixed graph |
| `dags/restaurant_wrong.dagitty` | the graph with the fake lever |
| `simulate.py` | synthetic diners generated from the fixed graph, with true effects |
| `analyze.py` | adjustment sets (pgmpy), naive / matching / IPW estimates, independence tests |
| `fake_lever_demo.py` | the wrong graph, the failed test, the fix |
| `AGENTS.md` | rules for an LLM agent acting as facilitator on a shared causal graph |
| `prompts/business_to_dag.md` | prompt for turning several stakeholders' beliefs into one DAG |

## References

- Cedric Chin, on data as a socio-technical system: "trusting data is intimately tied to who builds it, who presents it and how they think." ([Commoncog](https://commoncog.com/))
- Judea Pearl and Dana Mackenzie, *The Book of Why* (2018)
- Andrew Heiss, [Causal inference tutorials](https://www.andrewheiss.com/) (dagitty, MatchIt, WeightIt in R)
- [dagitty](https://www.dagitty.net/) for drawing and checking graphs in the browser
- [pgmpy](https://github.com/pgmpy/pgmpy), [DoWhy](https://github.com/py-why/dowhy) for causal inference in Python

MIT licence.
