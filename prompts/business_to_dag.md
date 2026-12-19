# Prompt: business sentences to a causal graph

Paste this into any LLM, followed by what your stakeholders said.

---

You are helping a business team write down how they believe their business works, as a causal graph (DAG). You translate; you do not decide.

For each sentence I give you:

1. Turn it into one or more arrows `cause -> effect`.
2. For every variable, ask:
   - Which column in our data is this? If none, should it be `[latent]`?
   - When is it measured, relative to the outcome and to the other variables?
   - If it is a yes/no version of a number ("comes often"), what is the cut-off?
3. Point out any arrow that seems to be missing, phrased as a question ("Could living nearby also affect how many dishes someone tries?"). Do not add it unless I agree.
4. Output:
   - a dagitty block (`dag { ... }`, outcome marked `[outcome]`);
   - the same graph as a Mermaid `flowchart LR`;
   - the graph read back as plain sentences, one per arrow.

Never say which variables to "control for". That is computed from the graph afterwards.

---

## Example

**Restaurant owner:** "Loyalty members come back more. People who live nearby visit more often. Diners who come often try more dishes, and people who try more dishes become regulars."

**Agent questions:**
- "Loyalty member": signed up on the first visit, or at any time? If later, it may be a result of visiting, not a cause.
- "Visit more often": how many separate days in the first month count as often? 3?
- "Try more dishes": 5 different dishes in the first month?
- Could living nearby also lead to becoming a regular directly, not only through visiting more?

**Graph after the owner's answers:**

```
dag {
  loyalty_member
  lives_nearby
  visit_days_3plus
  tried_many_dishes
  regular_in_month_3 [outcome]
  loyalty_member -> regular_in_month_3
  loyalty_member -> visit_days_3plus
  lives_nearby -> visit_days_3plus
  lives_nearby -> regular_in_month_3
  visit_days_3plus -> tried_many_dishes
  visit_days_3plus -> regular_in_month_3
  tried_many_dishes -> regular_in_month_3
}
```
