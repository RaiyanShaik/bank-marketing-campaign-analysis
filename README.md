# Bank Marketing Campaign Analysis

**Who should a bank call first, and how many subscribers does it miss if it can't call everyone?**

An analysis of 41,188 phone campaign records from [a Portuguese bank](https://archive.ics.uci.edu/dataset/222/bank+marketing) (2008–2010), using PostgreSQL, Python and Tableau. The bank was selling term deposits: savings locked away for a fixed period.

## Key findings

1. **A simple rule beat a predictive model in the fairest test.** Call recent subscribers first, past refusals last, and mobile before landline. In 2010, calling the top 30% of each month's list this way found 44.6% of subscribers, against 37.7% for the model and 30.0% for random order.
2. **The response rate alone misleads.** It rose from 19.5% in 2009 to 52.1% in 2010, but subscriptions fell by about half, on far fewer calls.
3. **Past refusals are not warm leads.** They respond better than new people overall (14.2% against 8.8%), but worse than new people called in the same months (18.9%).
4. **Recent subscribers may be worth more calls.** Their second and third calls brought 41.2 subscriptions per 100, against 36.2 for their first. This needs a test.

*Recent subscribers said yes to an earlier campaign and were last contacted within the past 27 days. Past refusals were contacted in an earlier campaign that did not succeed. New people were in no earlier campaign.*

**[Open the interactive dashboards on Tableau Public](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ExecutiveOverview)**

[![Response Drivers dashboard](tableau/screenshots/2_drivers.png)](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ExecutiveOverview)

![Share of subscribers found](docs/figures/gains.png)

**Read the full story: [case study](docs/CASE_STUDY.md).**

## What I got wrong

I re-tested every finding before finishing. Two did not hold as written:

- **"Call under-35s first."** It worked in 2009 and reversed in 2010.
- **"Past subscribers are the best audience."** True only for recent ones, because everyone in that group had been contacted within 27 days.

The [evidence review](docs/EVIDENCE_REVIEW.md) grades every claim. These are patterns, not proof of cause, so the recommendations come with the test that would prove them.

## What is in this repo

| Part | Where |
|---|---|
| SQL: three data layers, 14 data checks, 12 analysis files | [`sql/`](sql) |
| Python: statistics, models, robustness checks, test plans | [`python/`](python) |
| Model card: design, test results, drift, why not to deploy it | [`docs/model_card.md`](docs/model_card.md) |
| Tableau workbook with three dashboards, screenshots and guide | [`tableau/`](tableau) |
| Data dictionary and metric definitions | [`docs/data_dictionary.md`](docs/data_dictionary.md) |
| Saved results | [`docs/`](docs) |

## How it works

`raw` (source text, unchanged) → `staging` (typed, inferred year, quality flags) → `analytics` (facts and marts) → Python and Tableau.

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
- Every "past subscriber" had been contacted within the previous 27 days, so the findings do not cover customers who subscribed long ago.
- No call costs or deposit values, so profit cannot be measured.

## Data and license

Moro, S., Rita, P., & Cortez, P. (2014). Bank Marketing. UCI Machine Learning Repository. https://doi.org/10.24432/C5K306. CC BY 4.0. See [`DATA_LICENSE.md`](DATA_LICENSE.md).
