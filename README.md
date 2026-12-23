# Bank Marketing Campaign Analysis

**Who should a bank call first when it can't call everyone?**

**The situation:** A Portuguese bank phoned people to sell term deposits (savings locked away for a fixed period). A **subscriber** is someone who said yes. From 2008 to 2010, the bank made 105,754 calls and won 4,640 subscriptions.

**The answer:** Call people who said yes to a recent campaign first, people who said no before last, and mobile numbers before landlines. Calling just the first 30% of each month's list this way finds 41% of subscribers, instead of 30% in random order.

**[See the interactive dashboards](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/Results)** · **[Read the case study](docs/CASE_STUDY.md)**

*A portfolio project by Raiyan Shaik, using [public data](https://archive.ics.uci.edu/dataset/222/bank+marketing), PostgreSQL, Python and Tableau. The bank was not a client.*

## Words used here

| Term | Meaning |
|---|---|
| **Contacts** | Records in the data. One contact can take several calls |
| **Success rate** | Subscriptions ÷ contacts |
| **Said yes recently** | People who said yes to an earlier campaign and were last contacted within the past 27 days. The data files call them "recent", "past" or "previous" subscribers: it is the same group |
| **New people** | Never contacted in an earlier campaign |
| **Said no before** | People contacted in an earlier campaign who did not say yes. The data files call them "past refusals" |
| **Suggested order** | People who said yes recently first, then new people, then people who said no before, with mobile numbers before landlines in each group. The code calls it the "simple rule" |
| **Predictive model** | A statistical model that ranks people by how likely they are to say yes |
| **Odds** | The chance of a yes compared with the chance of a no. Twice the odds does not mean twice as many people said yes |

## The story in five charts

### 1. 2010 looked like the best year. It wasn't.

![Success rate and subscriptions by year](docs/figures/story_years.png)

The success rate rose from 4.8% to 52.1%. But the bank made far fewer calls in 2010 and won about half of 2009's subscriptions. **A success rate needs the number of subscriptions beside it.**

### 2. People aged 65 and over, and students, seem the best to call. Mostly, it's timing.

![Success rate by age and job, compared with everyone called in the same months](docs/figures/story_groups.png)

47% of people aged 65 and over said yes, against 9% of people aged 35 to 54. But in the months they were called, 42% of everyone said yes on average. Allowing for that, they were only about 12% above average. **Age and job are weak reasons to call someone first.**

### 3. History with the bank matters far more.

![Success rate by history with the bank in 2010](docs/figures/story_history.png)

Within the same month, people who said yes recently had 3.9 times the odds of subscribing that new people had. People who said no before had about a third lower odds than new people, so **they are not warm leads.**

### 4. A simple calling order did at least as well as a predictive model.

![Share of subscribers found](docs/figures/gains.png)

The suggested order puts people who said yes recently first, people who said no before last, and mobile before landline. Calling the first 30% of each month's list finds **41.3%** of subscribers in this order, 38.0% with the model and 30.0% in random order.

In the fairest test, on 2010, the two were nearly level at that 30% (44.6% and 43.5%), so I chose the simpler order.

### 5. After about 60% of the list, each yes takes far more calls.

![Calls per subscription in each tenth of the list](docs/figures/story_slices.png)

The last 40% of the list took 41% of the calls and brought 28% of the subscribers. The jump appears in both 2009 and 2010. The right place to stop depends on what a call costs and what a deposit is worth.

## What to do

**1. Said yes recently → 2. New people → 3. Said no before**

- **Call in this order,** with mobile numbers before landlines in each group.
- **Stop when a subscriber costs more than a deposit is worth.** Check the bottom 40% of the list first.
- **Test up to three calls to people who said yes recently.** In 2009 and 2010, their second and third calls brought 41.2 subscriptions per 100, against 36.2 for their first. The bank may have called back the keenest.

**What it's worth:** calling the first 30% of each list in this order reached about 340 more subscribers than random order would, over the 18 test months. The data has no costs or deposit values, so I can't put a profit on it.

**What I can't prove:** that the order *causes* more subscriptions. These are patterns in past calls, and I chose the order after seeing all the years. The [case study](docs/CASE_STUDY.md#recommendations) has the experiment that would settle it.

## Dashboards

**[Open the interactive dashboards on Tableau Public](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/Results)**

[![Calling order dashboard: calling the best 30% of people first finds 41% of all subscribers](tableau/screenshots/3_calling_order.png)](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/Callingorder)

## Check the proof

| Chart | Where to check it |
|---|---|
| 1. Success rate and subscriptions | [SQL](sql/analysis/10_calls_per_subscription.sql) · [Result](docs/results/history_by_year.csv) · [Dashboard](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/Results) |
| 2. Age and job | [Result](docs/results/group_ranking.csv) · [Same-month test](docs/results/same_month_comparisons.csv) · [Code](python/analysis/story.py) |
| 3. History | [SQL](sql/analysis/04_previous_outcome.sql) · [Same-month test](docs/results/same_month_comparisons.csv) · [Dashboard](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/Whotocall) |
| 4. The suggested order and the model | [Full test](docs/evidence/rule_by_evidence.csv) · [2010 test](docs/evidence/fair_comparison.csv) · [Code](python/analysis/evidence_review.py) · [Dashboard](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/Callingorder) |
| 5. When to stop | [Result](docs/results/list_slices.csv) · [Code](python/analysis/story.py) · [Dashboard](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/Callingorder) |
| Repeat calls | [SQL](sql/analysis/11_audience_and_repeat_calls.sql) · [Result](docs/results/repeat_calls.csv) |

## Find what you need

| I want to... | Go to |
|---|---|
| Explore the dashboards | [Tableau Public](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/Results) (three pages, with a dark mode) |
| Read the full story | [Case study](docs/CASE_STUDY.md) |
| Check how solid a claim is | [Evidence review](docs/EVIDENCE_REVIEW.md), including what I withdrew |
| Look at the SQL | [SQL guide](sql/README.md): one business question per file |
| Look at the Python and the model | [Python guide](python/README.md) and [model card](docs/model_card.md) |
| Find a result or a definition | [Documents and results](docs/README.md) and [data dictionary](docs/data_dictionary.md) |
| Run it myself | [Run it](#run-it) |

## How it works

1. **PostgreSQL** loads the source file (41,188 records), cleans it and checks it.
2. **SQL** answers 12 business questions.
3. **Python** runs the statistics, tests the model and draws the charts.
4. **The case study and Tableau dashboards** present the results.

What keeps the results honest:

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
