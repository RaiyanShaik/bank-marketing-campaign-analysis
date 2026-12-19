# Bank Marketing Campaign Analysis

**Who should a bank call first, and how many subscribers does it miss if it can't call everyone?**

An analysis of 41,188 phone campaign records from [a Portuguese bank](https://archive.ics.uci.edu/dataset/222/bank+marketing) (2008–2010), using PostgreSQL, Python and Tableau. The bank was selling term deposits: savings locked away for a fixed period.

## What I found

1. **A simple calling rule beat my predictive model in the fairest test.** Call people who said yes to the bank's last campaign first, people who said no last, and mobile numbers before landlines. In 2010, calling the first 30% of each month's list in this order found 44.6% of all subscribers, against 37.7% for the model and 30.0% for calling in random order.
2. **A better response rate hid a smaller result.** From 2009 to 2010, the share of contacts who subscribed rose from 19.5% to 52.1%, but subscriptions fell by about half, from 2,228 to 1,073. The bank had made 84% fewer calls. Judge a campaign by its subscriptions and calls, not its rate alone.
3. **People who said yes to the last campaign are the best to call first.** In 2010, 77% of them subscribed to a term deposit when called again, against 45% of people never contacted before. All had been contacted within the previous 27 days, so this may not hold for older customers.
4. **People who said no to the last campaign are not warm leads.** They seem better than new people overall (14.2% subscribed, against 8.8%), but only because more of them were called in good months. New people called in those same months did better (18.9%).

**What I would do:** test this calling order against random order before using it on every list, and report calls and subscriptions next to the response rate.

**[Open the interactive dashboards on Tableau Public](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ExecutiveOverview)**

[![Response Drivers dashboard](tableau/screenshots/2_drivers.png)](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ExecutiveOverview)

![Share of subscribers found](docs/figures/gains.png)

**Read the full story: [case study](docs/CASE_STUDY.md).**

## What I got wrong

I re-tested every finding before finishing, and withdrew or narrowed the ones that failed:

- **"Call people under 35 first."** Among people never contacted before, they did better than ages 35 to 59 in 2009 but worse in 2010. Combining the two years had hidden that.
- **"Past subscribers are the best people to call."** True only for recent ones. I had the days since last contact from the start, and did not check what it said about the group.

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
