# Case study: who should a bank call first?

**A Portuguese bank · 41,188 phone campaign records · May 2008 to November 2010 · PostgreSQL, Python, Tableau**

[Interactive dashboards on Tableau Public](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ExecutiveOverview)

## In short

- **A simple calling rule beat random order, and beat the model in the fairest test.** In 2010, calling the top 30% of each month's list in rule order found 44.6% of subscribers. The model found 37.7% and random order 30.0%.
- **The response rate was the wrong headline.** It rose from 4.8% to 52.1%, yet 2010 brought about half of 2009's subscriptions.
- **Extra calls to recent subscribers are worth testing.** Their second and third calls did better than their first, but the bank may have called back the keenest.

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

2008 used 73% of all calls for 29% of subscriptions. A manager shown only the response rate would call 2010 the best year. Over the same months, March to November, 2010 won 1,073 subscriptions and 2009 won 2,140.

**Why response rose is unknown.** With 2008's mix of history and channel, 2010 would still have had 37.0% response, so better lists explain only part of it.

Busier calling days also had lower response: each doubling of a day's records went with about 20% lower odds of a yes. The pattern is clear in 2008 and 2009, not in 2010. Weaker lists on big days may explain it.

### 2. History matters most

Compared within the same month, against people never contacted before:

- **Past subscribers** had 3.9 times the odds of subscribing. They are 3.3% of records and 19.3% of subscriptions, partly because 97% of their records date from 2009 and 2010, when response was higher for everyone. Average response in those months would already give them 12%.
- **They are recent subscribers.** All were last contacted within 27 days, half within five. A new yes may even belong to the same sale; the file cannot say.
- **Past refusals** had 0.67 times the odds. They look better than new people overall (14.2% against 8.8%), but only because more of them were called in good months.

Mobile had twice the odds of landline (1.98). Job, education and existing loans were of little or no use for targeting.

### 3. A simple rule beat the model in the fairest test

The rule: **past subscribers first, past refusals last, mobile before landline among equals.**

| Part of each month's list called | Random | Model | Rule | Missed by the rule |
|---|---|---|---|---|
| 20% | 20.0% | 26.8% | 29.4% | 70.6% |
| 30% | 30.0% | 38.0% | 41.2% | 58.8% |
| 50% | 50.0% | 59.2% | 61.7% | 38.3% |

This table flatters the rule, which was written after seeing every year. The earlier training records alone support "refusals last" and "mobile first", and those two parts find only 35.5% in the top 30%, less than the model.

**The fairer test is 2010.** By the end of 2009, the records already supported all three parts. In 2010 the rule found 44.6% of subscribers in the top 30%, against 37.7% for the model and 43.2% for a model retrained every month.

![Subscribers found](figures/gains.png)

The rule saves effort too. Its top 30% took 6.0 calls per subscription, against 8.6 in random order.

The model was also unfit for forecasting: it predicted 8.6% response, and the actual rate was 24.6%.

### 4. Repeat calls to recent subscribers look promising

In 2009 and 2010, a second or third call to a past subscriber brought 41.2 subscriptions per 100 calls. A first call to a new person brought 11.2. Of the 447 past subscribers who did not sign up, 50.3% got a single call, much like everyone else (47.2%). The file does not say why calls stopped; some may have given a firm no.

## Recommendations

| Priority | Action | Evidence | How to prove it |
|---|---|---|---|
| 1 | Order every list by the rule | Beat random order in all 18 test months. "Past subscribers first" covers recent subscribers only, and rests on 2009 and 2010 | Call half of each list in rule order and half in random order. About 5 months at 2009 volumes, or 19 if the gain is half as large |
| 2 | Test up to three calls to recent subscribers | A pattern only. The bank may have called back those who sounded keenest | Randomly stop after one call or allow three. About 6 months, even if the gain is half as large |
| 3 | Report calls and subscriptions beside the response rate | Direct from the data | No test needed |
| 4 | Test before another mass push | An association only | Compare the results of extra calls on randomly chosen days |
| 5 | Keep a ten-call limit | Calls after the tenth brought 0.5 subscriptions per 100, but 97% of them were in 2008, so little is left to save | No test needed |

Test lengths are planning estimates: they assume 2009 volumes or past group sizes, and a gain like the one seen.

**Break-even:** a call pays if it costs less than the value of one deposit divided by calls per subscription. The bank must supply both figures.

## What did not hold up

- **Weekday.** Monday looked worse and Wednesday better until calls were grouped by day.
- **Under-35s first.** They did better than ages 35 to 59 in 2009 (1.43 times the odds) but worse in 2010 (0.70).
- **People aged 60 and over.** The advantage appeared only among retired people. The groups are small, so this is a pattern, not proof.
- **Economic indicators.** They made the model's overall ranking worse on later data.

## Limitations

- These are associations. Nobody was randomly assigned a channel, an order or a number of calls.
- The rule was written after seeing all years. It added almost nothing in 2008, when few people had a history.
- Records are not people. One person may appear more than once.
- Everyone in the file was called, so it cannot show who would have subscribed anyway.
- There are no call costs or deposit values, so profit cannot be measured.
- It is one bank during a financial crisis. Years and calling days are inferred.

## See the work

[Evidence review](EVIDENCE_REVIEW.md) · [SQL](../sql) · [Python](../python) · [Model card](model_card.md) · [Data dictionary](data_dictionary.md) · [SQL results](sql_results.txt)

*Data: Moro, S., Rita, P., & Cortez, P. (2014). Bank Marketing. UCI Machine Learning Repository. https://doi.org/10.24432/C5K306. CC BY 4.0.*
