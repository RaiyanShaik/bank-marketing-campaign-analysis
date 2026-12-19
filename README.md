# Bank Marketing Campaign Analysis

**Who should a bank call first when it can't call everyone?**

**The situation:** A Portuguese bank phoned people to sell term deposits (savings locked away for a fixed period). A **subscriber** is someone who said yes. From 2008 to 2010, the bank made 105,754 calls and won 4,640 subscriptions.

**The answer:** Call people who said yes to a recent campaign first, people who said no before last, and mobile numbers before landlines. Calling just the first 30% of each month's list this way finds 41% of subscribers, instead of 30% in random order.

**[See the interactive dashboards](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ExecutiveOverview)** · **[Read the case study](docs/CASE_STUDY.md)**

*A portfolio project by Raiyan Shaik, using [public data](https://archive.ics.uci.edu/dataset/222/bank+marketing), PostgreSQL, Python and Tableau. The bank was not a client.*

## Words used here

| Term | Meaning |
|---|---|
| **Recent subscribers** | Said yes to an earlier campaign and were last contacted within the past 27 days. The dashboards and data files call them "past subscribers" |
| **Past refusals** | Contacted in an earlier campaign that did not succeed |
| **New people** | Never contacted in an earlier campaign |
| **The model** | A statistical model that ranks people by how likely they are to say yes |
| **Odds ratio** | 1 means no difference between two groups. 0.67 means about a third lower odds of a yes |

## Key findings

1. **A simple rule did at least as well as a predictive model.** Call recent subscribers first, past refusals last, and mobile before landline. Calling the top 30% of each month's list this way finds 41.3% of subscribers, against 38.0% for the model and 30.0% for random order. In 2010, with both using data up to 2009, the two were nearly level: 44.6% for the rule and 43.5% for the model.
2. **The response rate alone misleads.** It rose from 4.8% to 52.1%, but 2010 won about half of 2009's subscriptions, on far fewer calls.
3. **Past refusals are not warm leads.** They respond better than new people overall (14.2% against 8.8%), but worse within the same month (odds ratio 0.67, 95% interval 0.60–0.75).
4. **Recent subscribers may deserve more calls.** Their second and third calls brought 41.2 subscriptions per 100, against 36.2 for their first. The bank may have called back the keenest, so test it first.

## The calling order

```mermaid
flowchart LR
    A["<b>1. Recent subscribers</b><br/>77% said yes in 2010"] --> B["<b>2. New people</b><br/>45% said yes in 2010"] --> C["<b>3. Past refusals</b><br/>35% said yes in 2010"]
```

Within each group, call mobile numbers before landlines.

## Dashboards

**[Open the interactive dashboards on Tableau Public](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ExecutiveOverview)**

[![Response Drivers dashboard](tableau/screenshots/2_drivers.png)](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ExecutiveOverview)

![Share of subscribers found](docs/figures/gains.png)

The [case study](docs/CASE_STUDY.md) has the recommendations. Each comes with the experiment needed to prove it, because these findings are associations, not proof of cause.

## Check the proof

| Finding | Where to check it |
|---|---|
| 1. The rule and the model | [Full test](docs/evidence/rule_by_evidence.csv) · [2010 test](docs/evidence/fair_comparison.csv) · [Code](python/analysis/evidence_review.py) · [Dashboard](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/PredictiveTargeting) |
| 2. The response rate | [SQL](sql/analysis/10_calls_per_subscription.sql) · [Dashboard](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ExecutiveOverview) |
| 3. Past refusals | [SQL](sql/analysis/04_previous_outcome.sql) · [Result](docs/results/same_month_comparisons.csv) · [Dashboard](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ResponseDrivers) |
| 4. More calls to recent subscribers | [SQL](sql/analysis/11_audience_and_repeat_calls.sql) · [Result](docs/results/repeat_calls.csv) · [Dashboard](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ResponseDrivers) |

## Find what you need

| I want to... | Go to |
|---|---|
| Explore the dashboards | [Tableau Public](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ExecutiveOverview) (three pages, linked by buttons) |
| Read the full story | [Case study](docs/CASE_STUDY.md) |
| Check how solid a claim is | [Evidence review](docs/EVIDENCE_REVIEW.md), including what I withdrew |
| Look at the SQL | [SQL guide](sql/README.md): one business question per file |
| Look at the Python and the model | [Python guide](python/README.md) and [model card](docs/model_card.md) |
| Find a result or a definition | [Documents and results](docs/README.md) and [data dictionary](docs/data_dictionary.md) |
| Run it myself | [Run it](#run-it) |

## How it works

```mermaid
flowchart LR
    CSV["Source file<br/>41,188 records"] --> DB["PostgreSQL<br/>load, clean, check"]
    DB --> SQL["SQL<br/>12 business questions"]
    DB --> PY["Python<br/>statistics and model"]
    SQL --> OUT["Case study"]
    PY --> OUT
    PY --> TAB["Tableau dashboards"]
```

- **No leakage:** what is known only after a call, such as its length, sits in a separate table and never reaches the model.
- **Tested on later data:** models learn from the first 70% of records and are judged on the last 30%.
- **Fair comparisons:** groups are compared within the same month, with intervals that allow for calls made on the same day.

## Run it

Needs Docker and Python 3.12. Download the data ([`data/README.md`](data/README.md)) and copy `.env.example` to `.env`, then:

```bash
make setup db-up
make load transform validate
make analyze model export workbook
make test
```

## Limitations

- One bank, 2008–2010, during a financial crisis.
- The source has no dates or customer IDs. Years and calling days are inferred from the file order, and repeat contacts with one person cannot be linked.
- No call costs or deposit values, so profit cannot be measured.

## Data and license

Moro, S., Rita, P., & Cortez, P. (2014). Bank Marketing. UCI Machine Learning Repository. https://doi.org/10.24432/C5K306. CC BY 4.0. See [`DATA_LICENSE.md`](DATA_LICENSE.md).
