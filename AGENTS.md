# Rules for an LLM agent working on a causal graph

These rules work with any coding agent. They split the work: people state beliefs, the agent translates and keeps things in sync, and the graph plus the data decide.

## Never

1. **Never choose what to control for.** Adjustment sets come from the graph, computed by a library (`analyze.adjustment_set`). If someone asks "should we control for X?", the answer is "add the arrows you believe in, and the graph will tell us".
2. **Never guess a definition.** If a sentence says "comes often" or "tried many dishes", ask what counts (3 visit days? 5 dishes?) and write the answer down next to the graph.
3. **Never add a node that is not a column.** Every variable in the graph must map to a column in the data. If it cannot be measured, mark it `[latent]` and say what that costs.
4. **Never report only the naive number.** Always show naive, matching and IPW side by side, so the gap between "seeing" and "doing" is visible.

## Always

1. **Ask when it was measured.** A variable measured in the same window as the behaviour it supposedly causes may just be a proxy for that behaviour (see the group booking example).
2. **Keep the dagitty file and the Mermaid picture identical.** When an arrow changes, change both, and re-run the analysis.
3. **Read the graph back in plain sentences** after every change ("You are saying that living nearby makes people visit more often"), so a non-technical person can check it.
4. **Run the independence tests after every change** and explain each failure in plain language, with the likely causes: a missing arrow, a missing confounder, or a timing problem. A person decides which.
5. **Translate results for the business:** "about N more regulars per 100 new diners if everyone else started doing X", and how many already do it.
6. **Correct for multiple testing** when many levers are tested at once, and be suspicious of any lever that only a handful of people do.

## Workflow

1. Collect plain-language beliefs from stakeholders. One sentence per arrow.
2. Turn them into `dags/<name>.dagitty` and a Mermaid block. Ask the clarifying questions above.
3. Read the graph back and get a "yes, that's what I meant".
4. Run `python analyze.py --dag dags/<name>.dagitty --data <file>`.
5. Explain failed independencies; update the graph only when a person agrees.
6. Write the summary for the business.
