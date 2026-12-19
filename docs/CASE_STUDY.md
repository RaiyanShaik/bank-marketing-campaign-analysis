# Case study: who should a bank call first?

**A Portuguese bank · 41,188 phone campaign records · May 2008 to November 2010 · PostgreSQL, Python, Tableau**

[Interactive dashboards on Tableau Public](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ExecutiveOverview)

## The question

A bank phones people to sell term deposits: savings locked away for a fixed period. It cannot call everyone. **Who should it call first, and how many subscribers does it miss by stopping early?**

## The answer

1. **A simple calling rule beat my predictive model in the fairest test.** Call people who said yes to the bank's last campaign first, people who said no last, and mobile numbers before landlines. In 2010, calling the first 30% of each month's list in this order found 44.6% of all subscribers, against 37.7% for the model and 30.0% for calling in random order.
2. **A better response rate hid a smaller result.** From 2009 to 2010, the share of contacts who subscribed rose from 19.5% to 52.1%, but subscriptions fell by about half, from 2,228 to 1,073. The bank had made 84% fewer calls. Judge a campaign by its subscriptions and calls, not its rate alone.
3. **People who said yes to the last campaign are the best to call first.** In 2010, 77% of them subscribed to a term deposit when called again, against 45% of people never contacted before. All had been contacted within the previous 27 days, so this may not hold for older customers.
4. **People who said no to the last campaign are not warm leads.** They seem better than new people overall (14.2% subscribed, against 8.8%), but only because more of them were called in good months. New people called in those same months did better (18.9%).

## Words used here

| Term | Meaning |
|---|---|
| **Subscribed, or said yes** | Signed up for a term deposit in the current campaign |
| **Response rate** | Subscriptions divided by people contacted |
| **Recent subscribers** | Said yes to an earlier campaign, and were last contacted within the previous 27 days. The dashboards call them "Past subscriber". The data does not say what they bought then |
| **Past refusals** | Contacted in an earlier campaign that did not succeed |
| **New people** | Never contacted in an earlier campaign |
| **A month's list** | Everyone the bank contacted that month |
| **Random order** | Calling the list in no particular order: the first 30% finds 30% of subscribers |

## The data

The [UCI Bank Marketing](https://archive.ics.uci.edu/dataset/222/bank+marketing) file has one row per person contacted in a campaign: who they are, their history with the bank, how they were called, and whether they subscribed. One row can cover several calls, so 41,188 rows took 105,754 calls and won 4,640 subscriptions.

The file has no dates or customer IDs. It is in date order, so I worked out the years from the sequence of months. One person may appear in more than one row.

## How I kept it fair

- **Same month only.** Far more people said yes in some months than in others. I compared groups called in the same month, so a group could not look good just because it was called at a good time.
- **No peeking.** Some facts, such as how long a call lasted, are known only afterwards. I kept them out of the model.
- **Tested on later data.** The model learned from the first 70% of rows and was judged on the last 30%: 12,357 rows from April 2009 to November 2010.
- **Grouped by day.** People called on the same day share that day's luck, so the uncertainty ranges treat whole days as the unit.

## What I found

### 1. The response rate rose while subscriptions fell

| Year | Calls made | Subscriptions | Response rate | Calls needed per subscription |
|---|---|---|---|---|
| 2008 (from May) | 77,513 | 1,339 | 4.8% | 57.9 |
| 2009 | 24,320 | 2,228 | 19.5% | 10.9 |
| 2010 (to November) | 3,921 | 1,073 | 52.1% | 3.7 |

A manager shown only the response rate would call 2010 the best year. It won about half as many subscriptions as 2009, even when both years cover the same months, March to November (1,073 against 2,140).

**The data cannot say why the rate rose.** The bank called more recent subscribers and used more mobile numbers in 2010, but that explains only part of it. With 2008's mix of people, the 2010 rate would still have been 37.0%.

### 2. The last campaign's answer is the best guide

Share who subscribed, by how they answered the last campaign:

| Group | 2009 | 2010 |
|---|---|---|
| Recent subscribers | 56.8% | 77.0% |
| New people | 18.7% | 44.8% |
| Past refusals | 12.9% | 34.6% |

The order is the same in both years, and it holds when people are compared within the same month. 2008 is left out because only 35 recent subscribers were contacted that year.

**Mobile numbers also did better than landlines:** about twice the odds of a yes in the same month. Job, education and existing loans were of little or no use for deciding who to call.

### 3. A simple rule beat the model in the fairest test

**The rule:** call recent subscribers first, then new people, then past refusals. Within each group, call mobile numbers before landlines.

How many of a month's subscribers would the bank reach if it stopped partway down the list? Over the whole test period:

| Share of the list called | Random order | Model | Rule | Subscribers the rule misses |
|---|---|---|---|---|
| First 20% | 20.0% | 26.8% | 29.4% | 70.6% |
| First 30% | 30.0% | 38.0% | 41.2% | 58.8% |
| First 50% | 50.0% | 59.2% | 61.7% | 38.3% |

![Share of subscribers found as more of the list is called](figures/gains.png)

- **Against random order, the rule won in all 18 test months.** It also needed fewer calls for each subscription: 6.0 against 8.6, when calling the first 30%.
- **Against the model, 2010 is the fairest test.** I wrote the rule after seeing every year, which gives it an advantage in the table above. But data from 2008 and 2009 alone already supports every part of it, so 2010 is close to a fresh test. There the rule found 44.6% in the first 30%, and the model 37.7%. Retraining the model every month raised it to 43.2%, still behind the rule.
- **The model could not predict totals either.** It expected 8.6% of people to subscribe in the test period. 24.6% did.

### 4. Calling recent subscribers again looks promising

Subscriptions won per 100 calls, 2009 and 2010:

| Call | Recent subscribers | New people |
|---|---|---|
| First | 36.2 | 11.2 |
| Second or third | 41.2 | 10.0 |
| Fourth or later | 23.2 | 5.8 |

Half of the recent subscribers who did not subscribe again got only one call. More calls might win more of them, but the bank may have called back only those who sounded keen. Only an experiment can tell.

## What the bank should do

| | Action | Why | How to prove it |
|---|---|---|---|
| 1 | Report calls and subscriptions next to the response rate | The rate alone made 2010 look like the best year | No test needed |
| 2 | Call people in the order of the rule | It beat random order in every test month | Call half of each month's list by the rule and half in random order. About 5 months at 2009 volumes, or 19 if the gain is half as large |
| 3 | Test up to three calls to recent subscribers | Their second and third calls did at least as well as their first | Give half of them one call and half up to three. About 6 months, even if the gain is half as large |
| 4 | Test before another mass campaign | Busier calling days had lower response in 2008 and 2009. The reason is unknown | Add extra calls on randomly chosen days and compare |
| 5 | Keep a limit of ten calls per person | Calls after the tenth won 0.5 subscriptions per 100. The bank made almost none after 2008, so there is little left to save | No test needed |

The test lengths are planning estimates, based on past call volumes and the gains seen here.

**Is a call worth making?** Only if it costs less than the value of one deposit divided by the calls needed to win it. The bank would have to supply both figures.

## What I got wrong

Before finishing, I re-tested every finding year by year. Two lessons stand out:

- **I first advised calling people under 35 first among new people.** They did better than ages 35 to 59 in 2009, but worse in 2010. I had combined the two years, which hid the change. I withdrew the advice.
- **I called past subscribers the best people to call without checking who they were.** The data showed that all of them had been contacted within the previous 27 days. The finding stands, but only for recent subscribers.

Three other ideas also failed: choosing calls by weekday, calling people over 60 first, and adding economic data to the model. The [evidence review](EVIDENCE_REVIEW.md) grades every claim.

## What this cannot show

- **Cause.** The bank chose who to call and how. These are patterns, not proof that calling in a new order would win more subscriptions. That is why most actions come with a test.
- **Who would have subscribed without a call.** Everyone in the file was contacted.
- **Profit.** There are no call costs or deposit values.
- **Whether a second yes is new business.** Half of the recent subscribers had been contacted within the previous five days, so some may have been finishing the same sale.
- **How to treat very recent refusals.** 142 past refusals had been contacted within the previous month, and they did better than new people. The group is small, and the bank should look at it separately.
- **Other times and places.** This is one bank during a financial crisis. In 2008, when few people had a history with the bank, the rule added almost nothing.

## See the work

[Evidence review](EVIDENCE_REVIEW.md) · [SQL](../sql) · [Python](../python) · [Model card](model_card.md) · [Data dictionary](data_dictionary.md) · [SQL results](sql_results.txt)

*Data: Moro, S., Rita, P., & Cortez, P. (2014). Bank Marketing. UCI Machine Learning Repository. https://doi.org/10.24432/C5K306. CC BY 4.0.*
