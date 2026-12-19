# Case study: who should a bank call first?

**A Portuguese bank · 41,188 phone campaign records · May 2008 to November 2010 · PostgreSQL, Python, Tableau**

[Interactive dashboards on Tableau Public](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ExecutiveOverview)

## In short

1. **A simple rule beat a predictive model in the fairest test.** Call recent subscribers first, past refusals last, and mobile before landline. In 2010, calling the top 30% of each month's list this way found 44.6% of subscribers, against 37.7% for the model and 30.0% for random order.
2. **The response rate alone misleads.** It rose from 19.5% in 2009 to 52.1% in 2010, but subscriptions fell by about half, on far fewer calls.
3. **Past refusals are not warm leads.** They respond better than new people overall (14.2% against 8.8%), but worse than new people called in the same months (18.9%).
4. **Recent subscribers may be worth more calls.** Their second and third calls brought 41.2 subscriptions per 100, against 36.2 for their first. This needs a test.

*Recent subscribers said yes to an earlier campaign and were last contacted within the past 27 days. Past refusals were contacted in an earlier campaign that did not succeed. New people were in no earlier campaign.*

## The business question

The bank sells term deposits (savings locked away for a fixed period) by phone. It can't call everyone. Who should it call first, and how many subscribers does it miss?

## How the work was done

- **Data:** one row per contact, covering 105,754 calls and 4,640 subscriptions. [Source: UCI](https://archive.ics.uci.edu/dataset/222/bank+marketing).
- **Compare fairly:** response changed sharply over time, so groups were compared only with people called in the same month.
- **Test on later data:** the model learned from the first 70% of records and was judged on the last 30%.

## What I found

### 1. Response rose while results shrank

| | Calls | Subscriptions | Response | Calls per subscription |
|---|---|---|---|---|
| 2008 (from May) | 77,513 | 1,339 | 4.8% | 57.9 |
| 2009 | 24,320 | 2,228 | 19.5% | 10.9 |
| 2010 (to November) | 3,921 | 1,073 | 52.1% | 3.7 |

A manager shown only the response rate would call 2010 the best year.

### 2. Recent subscribers respond best

| Who said yes | 2009 | 2010 |
|---|---|---|
| Recent subscribers | 56.8% | 77.0% |
| New people | 18.7% | 44.8% |
| Past refusals | 12.9% | 34.6% |

Mobile also had about twice the odds of landline. Job, education and existing loans were of little or no use.

### 3. A simple rule did the job of a model

Share of subscribers found across the full test period:

| Part of each list called | Random | Model | Rule |
|---|---|---|---|
| 20% | 20.0% | 26.8% | 29.4% |
| 30% | 30.0% | 38.0% | 41.2% |
| 50% | 50.0% | 59.2% | 61.7% |

![Subscribers found](figures/gains.png)

The rule beat random order in all 18 test months. I wrote it after seeing every year, which favors it here, so 2010 is the fairer test: data up to 2009 already supported every part of it.

Even so, calling half the list misses 38% of subscribers.

## What the bank should do

| Action | How to prove it |
|---|---|
| **Call in the order of the rule** | Call half of each list by the rule and half at random, for about 5 months (19 if the gain is half as large) |
| **Try up to three calls to recent subscribers** | Compare one call with up to three, for about 6 months |
| **Report calls and subscriptions beside the response rate** | No test needed |

## What I got wrong

I re-tested every finding before finishing. Two did not hold as written:

- **"Call under-35s first."** It worked in 2009 and reversed in 2010.
- **"Past subscribers are the best audience."** True only for recent ones, because everyone in that group had been contacted within 27 days.

## Limitations

- These are patterns, not proof of cause: the bank chose who to call.
- There are no call costs or deposit values, so profit can't be measured.
- It is one bank during a financial crisis.

The [evidence review](EVIDENCE_REVIEW.md) grades every claim and lists the smaller limits.

[SQL](../sql) · [Python](../python) · [Model card](model_card.md) · [Data dictionary](data_dictionary.md)

*Data: Moro, S., Rita, P., & Cortez, P. (2014). Bank Marketing. UCI Machine Learning Repository. https://doi.org/10.24432/C5K306. CC BY 4.0.*
