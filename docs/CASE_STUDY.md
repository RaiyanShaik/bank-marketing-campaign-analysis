# Case study: who should a bank call first?

**A Portuguese bank · 41,188 phone campaign records · May 2008 to November 2010 · PostgreSQL, Python, Tableau**

[Interactive dashboards on Tableau Public](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ExecutiveOverview)

## In short

- **The response rate was the wrong headline.** It rose from 4.8% to 52.1%, while calls fell 95% and 2010 won about half of 2009's subscriptions.
- **Recent subscribers were the most responsive group,** in both 2009 and 2010.
- **A simple calling order beat random order.** The first 30% of each month's list held 41% of subscribers, against 30% at random. In 2010, the fairest test, it also beat the model.
- **The model could not forecast.** It predicted 8.6% response; the actual rate was 24.6%.

**Recommendation:** call recent subscribers first, past refusals last, and mobile before landline. Test that order before a full rollout, and report calls and subscriptions beside the response rate.

## The business question

The bank sells term deposits by phone. How can it get more subscriptions from the calls it can afford to make?

## The data

The [UCI Bank Marketing](https://archive.ics.uci.edu/dataset/222/bank+marketing) file has one row per contact record: who the person is, their history with the bank, how they were called, and whether they subscribed. It has no dates and no customer IDs. The file is in date order, so years were inferred from the sequence of months.

One record can cover several calls: 41,188 records took 105,754 calls and won 4,640 subscriptions.

## How the work was done

1. **Build:** raw text was loaded unchanged, then typed, flagged and split into tables. What is known only after a call is stored separately, so it cannot leak into a model.
2. **Compare fairly:** response changed sharply over time, so groups were compared only with people called in the same month.
3. **Allow for shared days:** people called on one day share that day's luck. Intervals therefore treat whole days, not single people, as the unit.
4. **Test on later data:** models learned from the first 70% of records and were judged once on the last 30%.

## What we found

### 1. Response soared while results shrank

| | Calls | Subscriptions | Response | Calls per subscription |
|---|---|---|---|---|
| 2008 (from May) | 77,513 | 1,339 | 4.8% | 57.9 |
| 2009 | 24,320 | 2,228 | 19.5% | 10.9 |
| 2010 (to November) | 3,921 | 1,073 | 52.1% | 3.7 |

2008 used 73% of all calls for 29% of subscriptions. A manager shown only the response rate would call 2010 the best year, yet over the same months, March to November, 2010 won 1,073 subscriptions and 2009 won 2,140.

The data cannot say why response rose. Better lists explain only part: with 2008's mix of history and channel, 2010 would still have had 37.0% response.

### 2. Recent subscribers respond best

Compared within the same month, against people never contacted before:

| Group | Odds of subscribing |
|---|---|
| Past subscribers | 3.9 times |
| Past refusals | 0.67 times |

- **"Past" means recent.** Every past subscriber had been contacted within the previous 27 days, half within five. This says nothing about customers who subscribed long ago.
- **Past refusals are not warm leads.** They look better than new people overall (14.2% against 8.8%), but new people called in the same months did better still (18.9%).
- **Mobile had twice the odds of landline** (1.98). Job, education and existing loans were of little or no use for targeting.

### 3. A simple rule beat the model in the fairest test

The rule: **past subscribers first, past refusals last, mobile before landline among equals.**

| Part of each month's list called | Random | Model | Rule | Missed by the rule |
|---|---|---|---|---|
| 20% | 20.0% | 26.8% | 29.4% | 70.6% |
| 30% | 30.0% | 38.0% | 41.2% | 58.8% |
| 50% | 50.0% | 59.2% | 61.7% | 38.3% |

The rule beat random order in all 18 test months. Its lead over the model is less certain here, because I wrote the rule after seeing every year.

**2010 is the fairest test.** By the end of 2009, the records already supported all three parts of the rule. In 2010 it found 44.6% of subscribers in the top 30%, against 37.7% for the model and 43.2% for a model retrained every month.

![Subscribers found](figures/gains.png)

The rule saves effort too. Its top 30% took 6.0 calls per subscription, against 8.6 in random order.

The model was also unfit for forecasting: it predicted 8.6% response, and the actual rate was 24.6%.

### 4. Repeat calls to recent subscribers look promising

In 2009 and 2010, a second or third call to a past subscriber brought 41.2 subscriptions per 100 calls, against 36.2 for their first call and 11.2 for a new person's first. Half of those who did not sign up got only one call. The bank may have called back the keenest, so this needs an experiment.

## Recommendations

| Priority | Action | Evidence | How to prove it |
|---|---|---|---|
| 1 | Order every list by the rule | Beat random order in all 18 test months. Covers recent subscribers only | Call half of each list in rule order and half in random order. About 5 months at 2009 volumes, or 19 if the gain is half as large |
| 2 | Test up to three calls to recent subscribers | A pattern only. The bank may have called back those who sounded keenest | Randomly stop after one call or allow three. About 6 months, even if the gain is half as large |
| 3 | Report calls and subscriptions beside the response rate | Direct from the data | No test needed |
| 4 | Test before another mass push | An association only | Compare the results of extra calls on randomly chosen days |
| 5 | Keep a ten-call limit | Calls after the tenth brought 0.5 subscriptions per 100, but 97% of them were in 2008, so little is left to save | No test needed |

Test lengths are planning estimates: they assume 2009 volumes or past group sizes, and a gain like the one seen.

**Break-even:** a call pays if it costs less than the value of one deposit divided by calls per subscription. The bank must supply both figures.

## What I got wrong

Before finishing, I re-tested every finding year by year. Two lessons stand out:

- **I first recommended calling under-35s first. The pattern reversed.** They had 1.43 times the odds of ages 35 to 59 in 2009, but 0.70 in 2010. I had pooled the years, which hid it. I withdrew the advice.
- **I called past subscribers the best audience without checking who they were.** The file showed they were all contacted within the previous 27 days. The finding stands, but only for recent subscribers.

Other ideas that failed: choosing calls by weekday, calling over-60s first (the advantage appeared only among retired people), and adding economic indicators to the model. The [evidence review](EVIDENCE_REVIEW.md) grades every claim.

## Limitations

- These are associations. Nobody was randomly assigned a channel, an order or a number of calls.
- The rule was written after seeing all years. It added almost nothing in 2008, when few people had a history.
- The rule puts all past refusals last. A small group refused within the previous month (142 records in 2009 and 2010) and did better than new people, so the bank should look at them separately.
- Records are not people. One person may appear more than once.
- Everyone in the file was called, so it cannot show who would have subscribed anyway.
- There are no call costs or deposit values, so profit cannot be measured.
- It is one bank during a financial crisis. Years and calling days are inferred.

## See the work

[Evidence review](EVIDENCE_REVIEW.md) · [SQL](../sql) · [Python](../python) · [Model card](model_card.md) · [Data dictionary](data_dictionary.md) · [SQL results](sql_results.txt)

*Data: Moro, S., Rita, P., & Cortez, P. (2014). Bank Marketing. UCI Machine Learning Repository. https://doi.org/10.24432/C5K306. CC BY 4.0.*
