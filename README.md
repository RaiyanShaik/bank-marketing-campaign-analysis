# Bank Marketing Campaign Analysis

**Status:** SQL pipeline, statistics and predictive models complete. Dashboards and case study are next.

## Business question

How can a bank make direct marketing more efficient by prioritizing customers most likely to subscribe to a term deposit?

## Company and data

| Company (linked to data source) | Data |
|---|---|
| [A Portuguese bank](https://archive.ics.uci.edu/dataset/222/bank+marketing) (name not disclosed) | 41,188 phone campaign contacts, 2008–2010 |

See `DATA_LICENSE.md` for source and terms, and `data/README.md` for download steps.

## Findings so far

Each question starts from a decision the bank's marketing team has to make. Response rates changed sharply over time (4.8% in 2008, 19.5% in 2009, 52.1% in 2010), so every comparison was also made between people contacted in the same month.

An odds ratio of 1 means no difference; 2 means double the odds of subscribing. Brackets show 95% confidence intervals.

| Marketing decision | What the data shows | Same-month odds ratio | What to do with it |
|---|---|---|---|
| Who should we call first? | Previous subscribers are 3.3% of contacts but 19.3% of subscriptions. They responded at 65.1%, against 8.8% for people with no earlier contact. | 3.87 (3.37–4.45) | Put them at the top of the call list |
| Should we call past refusals again? | They look better than new people overall (14.2% against 8.8%), but only because more of them were called in high-response months. Within a month they do worse. | 0.67 (0.60–0.75) | Do not treat them as warm leads |
| Which number should we try first? | Cellular leads 14.7% to 5.2% overall. Timing inflates the gap, but cellular still led in 19 of the 22 months with at least 10 contacts on each channel. | 1.98 (1.73–2.26) | Prefer cellular, and test it |
| Should we limit calls per person? | The first three calls each brought 4.4 to 5.6 subscriptions per 100 calls. Calls after the tenth brought 0.5. Stopping at 10 would have saved 5,386 calls (5.1%) and missed 27 subscriptions (0.6%). | 0.55 (0.37–0.82), 11 or more calls against one | Test a cap at 10. A cap at 3 would have missed 12.0% of subscriptions |
| Should we target by job or education? | Students (31.4%) and retired people (25.2%) stand out, but no job or education group differs clearly from the comparison group once age, channel and history are included. | Students 1.24 (1.05–1.46) | Not on these alone; age is slightly more useful |
| Do existing loans matter? | No clear difference for housing or personal loans. | 0.97 and 0.98, both including 1 | Leave out of targeting rules |

**These are associations, not proof of cause.** Nobody was randomly assigned a channel or number of calls, and calling stops once someone subscribes. Recommendations to test need a controlled experiment. The call figures assume a yes came on the last recorded call. The drop after ten calls also appears in 2009–2010, but 97% of those late calls were made in 2008.

Economic conditions and month-to-month changes were also analyzed. They are background for forecasts rather than something marketing can act on, and they rest on only 26 months.

Further evidence: `docs/new_people_by_age.csv`, `docs/rule_with_age.csv`, `docs/repeat_calls.csv`, `docs/daily_volume.csv`, `docs/rule_test_plan.csv` and `docs/weekday_check.csv`.

Evidence: [`docs/sql_results.txt`](docs/sql_results.txt), [`docs/same_month_comparisons.csv`](docs/same_month_comparisons.csv) and [`docs/adjusted_odds_ratios.csv`](docs/adjusted_odds_ratios.csv), all produced by `make analyze`.

## What did each subscription cost in calls?

| | Calls | Subscriptions | Response per record | Calls per subscription |
|---|---|---|---|---|
| 2008 (from May) | 77,513 | 1,339 | 4.8% | 57.9 |
| 2009 | 24,320 | 2,228 | 19.5% | 10.9 |
| 2010 (to November) | 3,921 | 1,073 | 52.1% | 3.7 |

- **A rising response rate was not simply success.** By 2010 the bank made far fewer calls, and won fewer subscriptions than in 2009. Report calls and subscriptions next to the rate.
- **Effort and results were far apart.** 2008 used 73.3% of all calls for 28.9% of subscriptions.
- **Counting calls confirms who to call first.** In 2010, past subscribers took 2.4 calls per subscription, new people 4.3 and past refusals 5.6. The order was the same in 2009. In 2008 there were too few people with a history to compare.
- **Busier calling days had lower response.** Comparing similar people in the same month, each doubling of a day's records went with about 20% lower odds of a yes (95% interval 13% to 27%). It is clear in 2008 and 2009, not in 2010, and it also holds among people called only once. This may reflect weaker lists on big days rather than volume itself. Before another mass push, test whether the extra calls still pay.
- **Break-even:** a call is worth making if it costs less than the value of one new deposit divided by calls per subscription. The data has neither figure, so the bank must supply them.

## Would a predictive model do better?

**Not on this data.** Two models were trained on the first 70% of records and tested once on the last 30% (April 2009 to November 2010). The chosen one was compared with a simple rule from the findings above: past subscribers first, past refusals last, cellular before telephone.

| If the bank calls only... | Subscribers found, random order | Model | Simple rule | Missed by the rule |
|---|---|---|---|---|
| the top 20% of each month's list | 20.0% | 26.8% | 29.4% | 70.6% |
| the top 30% | 30.0% | 38.0% | 41.2% | 58.8% |
| the top 50% | 50.0% | 59.2% | 61.7% | 38.3% |

![Share of subscribers found](docs/figures/gains.png)

- **Use the rule, not the model.** It is as good or better, needs no upkeep, and a call centre can follow it.
- **Ordering the list helps, but modestly.** Calling half the list still misses more than a third of subscribers.
- **Do not forecast volume with the model.** It predicted 8.6% response; the actual rate was 24.6%. Retraining monthly narrows this gap but does not clearly beat the rule.
- **Caution:** the rule was written after seeing all years, so the comparison leans its way. See the test plan below.
- **The rule needs contact history.** It added almost nothing in 2008 (5.0% against 4.8% for random order), when nearly everyone was new. New people are 86% of all records, and the rule sorts them only by channel. Age helps: see the next section.

Details: [`docs/model_card.md`](docs/model_card.md).

Timing also explains most of the link between previous outcome and response: Cramér's V falls from 0.32 overall to 0.12 within the same month ([`docs/trait_associations.csv`](docs/trait_associations.csv)).

## Two ways to improve the rule

**1. Sort new people by age.** New people are 86% of records, and the rule ordered them only by channel. Compared with ages 35 to 59 in the same month, new people under 35 had higher odds of a yes (1.22, 1.12 to 1.32), and the gap appears in 2008 and in 2009–2010 separately. Those aged 60 and over did too (1.31, 1.04 to 1.59), though this is clear only when all years are combined.

Calling these two groups first among new people raises the share of subscribers found in the top 30% of the list from 41.2% to 43.2% (gain of 1.9 points, 0.6 to 2.7).

**2. Do not give up on past subscribers after one call.** In 2009–2010:

| Call to a past subscriber | Yes per 100 calls | Same-month odds against a first call to a new person |
|---|---|---|
| First | 36.2 | 2.49 (2.08–2.92) |
| Second or third | 41.2 | 3.23 (2.76–3.89) |
| Fourth or later | 23.2 | 1.54 (1.14–2.18) |

A first call to a new person brought 11.2. Yet of the 447 past subscribers who did not sign up, 225 (50.3%) got only one call. Test at least three calls for past subscribers instead of one limit for everyone.

Both are ideas to test. The age groups were chosen after seeing this data, including the test period, and the bank may have kept calling the people who seemed most interested.

## How to prove the rule works

Split each month's list at random in two. Call one half in rule order and the other in random order, each until 30% has been called, on the same days and by the same staff. Then compare response among those called.

| If conditions are like... | Random → rule response | People to call per group | List needed | Time at that year's volume |
|---|---|---|---|---|
| 2010, gain as observed | 52.1% → 77.5% | 55 | 367 | about 2 months |
| 2010, half the gain | 52.1% → 64.8% | 237 | 1,580 | about 7 months |
| 2009, gain as observed | 19.5% → 25.1% | 853 | 5,687 | about 5 months |
| 2009, half the gain | 19.5% → 22.3% | 3,262 | 21,747 | about 19 months |
| 2008 | 4.8% → 5.0% | 374,191 | Not practical | Not practical |

Plan for half the gain, because the rule was written after seeing this data. (80% power, 5% significance.)

## What we checked and rejected

**Time since the last campaign, and number of earlier contacts.** Neither showed a clear difference, among past subscribers and past refusals respectively (exploratory check, not part of the pipeline).

**Best weekday.** Monday looked worse and Wednesday better, but people called on the same day share that day's luck. Once grouped by calling day, no weekday differs clearly from Friday. The main findings above pass the same check ([`docs/calling_day_check.csv`](docs/calling_day_check.csv)).

## How it works

`raw` (source text, unchanged) → `staging` (typed, inferred year, quality flags) → `analytics` (facts and marts). Information known only after a call is kept in a separate table, so it cannot leak into a predictive model. Definitions are in [`docs/data_dictionary.md`](docs/data_dictionary.md).

## Run it

Needs Docker and Python 3.12. First download the data (`data/README.md`) and copy `.env.example` to `.env`, then:

```bash
make setup db-up
make load transform validate
make analyze model
make test
```

## Limitations

- One bank, 2008–2010, during unusual economic conditions.
- A contact record can cover several calls: 41,188 records took 105,754 calls, so 11.3% is the response per record, not per call.
- The source has no dates or customer IDs. Years are inferred from the file order, and repeat contacts with one person cannot be linked, so the confidence intervals may be too narrow.
