# Model card: who to call first

**Verdict: do not deploy this model.** It ranks people better than chance, but a three-line rule does at least as well and needs no retraining. The rule is the recommendation; the model is the evidence for it.

All numbers come from `make model` and are saved in [`docs/model/`](model/).

## Purpose

- **Decision:** when the bank can only call some of the people on a month's list, who comes first?
- **Target:** `subscribed`, whether the contact ended in a term deposit.
- **Prediction time:** just before the call.

## Data and split

| | Records | Period | Response |
|---|---|---|---|
| Training: first 70% by file order | 28,831 | May 2008 to April 2009 | 5.6% |
| Test: last 30% | 12,357 | April 2009 to November 2010 | 24.6% |

Nothing is shuffled. The response rate more than quadruples between the two periods, which is the main difficulty.

## Inputs

**Used (12):** job, marital status, education, credit default, housing loan, personal loan, age, previous outcome, previous contacts, days since the previous campaign, channel, weekday.

**Left out:**

| Input | Why |
|---|---|
| `duration` | Known only after the call. Never loaded by the modeling code. |
| `campaign` | The final number of calls, also known only afterwards. Used in a sensitivity run only. |
| Month and year | Training covers less than a year, so a model could only memorise which months were good. |
| Five economic indicators | Tested as an alternative and lost: 0.5269 at best against 0.5288 on training folds. |

## How the model was chosen

Eighteen candidates (logistic regression and gradient boosting, with and without economic indicators) were each trained on earlier months and checked on later ones, four times, using training rows only. Boosting had to beat logistic regression by 0.01 to justify its complexity; this was fixed before any test row was scored. Best boosting reached 0.5289 and best logistic 0.5288, so **logistic regression** was chosen. The choice of inputs was close: see [Fitting stopped early](#fitting-stopped-early).

Those scores are close to 0.5, which is chance. In 2008 almost nobody had a contact history, and nothing else separated people well within a month.

**Main measure: same-month AUC.** It is the chance that a subscriber is ranked above a non-subscriber *from the same month*. Ordinary ROC-AUC also rewards knowing which months were good, which does not help anyone build a call list.

## Test results

| Variant | Usable before the call? | Same-month AUC | ROC-AUC | PR-AUC | Brier |
|---|---|---|---|---|---|
| **Logistic (chosen)** | Yes | **0.583** | 0.626 | 0.389 | 0.204 |
| Logistic + economy | Yes | 0.574 | 0.424 | 0.248 | 0.202 |
| Boosting | Yes | 0.594 | 0.674 | 0.411 | 0.199 |
| Boosting + economy | Yes | 0.577 | 0.558 | 0.317 | 0.185 |
| Logistic + `campaign` | No | 0.595 | 0.663 | 0.421 | 0.200 |
| Boosting + `campaign` | No | 0.593 | 0.670 | 0.407 | 0.199 |

- A model with no skill would have a PR-AUC of 0.246, the response rate.
- Boosting did slightly better on the test rows. The choice was not changed afterwards, because picking the test winner would make the test meaningless.
- Economic indicators made the overall ranking worse (0.424 is below chance): the test period's economy lay outside most of what the model had seen.
- Even the after-the-call `campaign` count adds little. The two economy variants with `campaign` are in `test_metrics.csv`.

## The model against a simple rule

The rule: **recent subscribers first, past refusals last, and cellular before telephone among equals.**

Share of all subscribers found when only part of each month's list is called:

| Called | Random | Model | Simple rule | Model minus rule (95% interval, points) |
|---|---|---|---|---|
| Top 20% | 20.0% | 26.8% | 29.4% | −2.6 (−4.1 to −0.8) |
| Top 30% | 30.0% | 38.0% | 41.3% | −3.3 (−5.0 to −0.8) |
| Top 50% | 50.0% | 59.2% | 61.7% | −2.5 (−5.1 to −0.8) |

Same-month AUC is 0.583 for the model and 0.596 for the rule; that gap could be chance (−0.044 to 0.021). Intervals redraw whole calling days, because people called on one day are not independent.

![Subscribers found](figures/gains.png)

*In this chart, "suggested order" is the simple rule. The dashboard and case study use that name.*

**The rule needs contact history.** In 2008, when nearly everyone was new, it found 5.0% response against 4.8% for random order. Its value comes from 2009 and 2010.

**The rule has some hindsight.** It came from Day 2, which looked at every year, including the test period. Training rows alone support "refusals last" (odds ratio 0.56, 0.44 to 0.69, redrawing whole calling days). "Cellular first" is borderline (1.30, 0.98 to 1.77): it looked clear only when calls on the same day were treated as unrelated. They do not prove "recent subscribers first": there were only 50 such people (1.35, 0.48 to 2.53). So the comparison above leans in the rule's favour: "refusals last" and "cellular first" alone find 35.5% at the top 30%, 2.5 points less than the model (−4.7 to −0.6).

**2010 alone is the fairer test, if both use the same data.** Records from 2008 and 2009 already support all three parts (recent subscribers 3.71, refusals 0.68, cellular 1.59, all clear). In 2010 the full rule found 44.6% at the top 30%, against 43.5% for this model retrained once on 2008 and 2009: 1.0 points more (0.1 to 2.4). Treat that gap as borderline: with the model fitted fully, a second method gives 0.0 to 2.2. The model as tested above, which stopped learning in April 2009, found only 37.7% in 2010, so most of that gap came from being out of date. See `docs/evidence/`.

## Fitting stopped early

The logistic model was fitted with the software's default stopping rule, which ended before the best fit was reached and gave no warning. A separate rebuild on 2026-12-23 found this. The published numbers are correct for the model as fitted. Fitted fully, with the same inputs and settings:

| | As published | Fitted fully |
|---|---|---|
| Same-month AUC | 0.583 | 0.583 |
| ROC-AUC | 0.626 | 0.656 |
| PR-AUC | 0.389 | 0.421 |
| Average prediction (actual 24.6%) | 8.6% | 9.3% |
| Found at top 20% / 30% / 50% | 26.8% / 38.0% / 59.2% | 27.2% / 38.5% / 59.1% |
| Behind the rule at 30%, points | 3.3 | 2.7 (0.3 to 4.4) |

The verdict does not change. The choice of inputs is less certain: on training folds, logistic models with and without economic indicators then tie at 0.5264.

## Threshold

The threshold with the best F1 on training folds was 0.0215. On the test rows it selects 99.6% of people: precision 24.5%, recall 99.5%, F1 0.394.

| | Subscribed | Did not |
|---|---|---|
| Selected | 3,020 | 9,293 |
| Not selected | 14 | 30 |

A fixed probability cut-off is therefore useless here. Call down a ranked list until capacity runs out instead. Precision and recall at every 5% step are in `tradeoff.csv`.

## Calibration

The average prediction was 8.6% and the actual response was 24.6%. **Do not use the scores to forecast subscriptions.**

![Calibration](figures/calibration.png)

## Drift

Retraining before every month, from May 2009 on, raised the top-30% share found to 41.2%, level with the rule's 41.5% over the same months. In 2010 alone, at the 30% and 50% cut-offs, the rule was still ahead of both retrained models. Retraining also moved predictions closer to reality, but they stayed too low. It assumes each month's results are known before the next begins.

![Drift](figures/drift.png)

There are no records for January and February 2010.

## What the model relies on

Shuffling an input and measuring the loss in same-month AUC: previous contacts (0.026), days since the previous campaign (0.024), channel (0.020), previous outcome (0.013) and credit default (0.011). Contact history and channel are the same things the rule uses. Age, loans and weekday added nothing measurable. History inputs overlap, so read them as a group: their order changes from one shuffle to the next, and when the model is fitted fully.

## Intended use

- Evidence for how to order a call list, and a baseline for a future model with better customer data.

## Not suitable for

- Forecasting how many people will subscribe.
- Decisions about credit, pricing or eligibility.
- Claiming that calling someone causes a subscription. Nobody was randomly assigned a call.
- Other banks, countries or years without new testing.

## Limitations

- One bank, 2008 to 2010, during a financial crisis.
- No customer ID: the same person may appear in both training and test, and intervals may be too narrow.
- Everyone in the file was called, so nothing is known about people the bank chose not to call.
- Counts are contact records, not phone calls. One record can cover several calls.
- Age, marital status and job are personal traits. A fairness review would be needed before real use.

## Reproducibility

Random seed 42. Two runs gave identical metric files. Scores for the test rows are in `analytics.model_scores`.
