# Model validation checklist

The AML Risk Lab uses illustrative rules, not a calibrated predictive model.

| Check | Expected behaviour |
|---|---|
| No review signals | Score zero |
| Single 25-point signal | Low priority |
| Unusual activity alone | Medium priority (40 points) |
| Unusual activity plus a 25-point signal | High priority (65 points) |
| All signals | Score capped at 100 |
| Insufficient transaction history | Historical comparison skipped |
| Future transactions added | Earlier historical comparisons remain unchanged |

## Evaluation plan

Create a separately labeled synthetic dataset with both ordinary and deliberately unusual scenarios. Compare the review queue with those labels using precision, recall and alert volume. Inspect missed scenarios and unnecessary alerts before changing rule weights. Labels represent simulated review-worthy behaviour, not confirmed money laundering.

## Governance

Record rule changes, assumptions, test results and known limitations. Keep human review separate from automated prioritisation. Never use real customer data in this public project.

This is a proposed validation checklist; it does not report newly executed tests or measured model performance.
