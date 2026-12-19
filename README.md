# Bank Marketing Campaign Analysis

**Who should a bank call first, and how many subscribers does it miss if it can't call everyone?**

An analysis of 41,188 phone campaign records from [a Portuguese bank](https://archive.ics.uci.edu/dataset/222/bank+marketing) (2008–2010), using PostgreSQL, Python and Tableau.

## What I found

1. **The response rate was misleading.** It rose from 4.8% to 52.1%, but calls fell 95% and 2010 won about half of 2009's subscriptions.
2. **Recent subscribers were the most responsive group.** They had 3.9 times the odds of new people called in the same month, and led in both 2009 and 2010. "Recent" matters: all had been contacted within the previous 27 days.
3. **A simple calling order beat random order.** The first 30% of each month's list held 41% of subscribers, against 30% at random. In 2010, the fairest test, it also beat my model: 44.6% against 37.7%.
4. **The model could not forecast.** It predicted 8.6% response; the actual rate was 24.6%.

**What I would do:** call recent subscribers first, past refusals last, and mobile before landline. Test it against random order before a full rollout.

**[Open the interactive dashboards on Tableau Public](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ExecutiveOverview)**

[![Response Drivers dashboard](tableau/screenshots/2_drivers.png)](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ExecutiveOverview)

![Share of subscribers found](docs/figures/gains.png)

**Read the full story: [case study](docs/CASE_STUDY.md).**

## What I got wrong

I re-tested every finding before finishing, and withdrew or narrowed the ones that failed:

- **"Call under-35s first."** It held in 2009 and reversed in 2010. Pooling the two years had hidden that.
- **"Past subscribers are the best audience."** True only for recent ones. I had the days-since-contact field from the start and did not check what it said about the group.

The [evidence review](docs/EVIDENCE_REVIEW.md) grades every claim. These are patterns in past campaigns, not proof of cause, so each recommendation comes with the test that would prove it.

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
