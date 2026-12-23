# Case study: who should a bank call first?

**A Portuguese bank · 41,188 phone campaign records · May 2008 to November 2010 · PostgreSQL, Python, Tableau**

[Interactive dashboards on Tableau Public](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/Results)

## In short

- **A simple calling order did at least as well as a predictive model.** Call people who said yes recently first, people who said no before last, and mobile before landline. Calling the top 30% of each month's list this way finds 41.3% of subscribers, about 340 more than random order over the 18 test months. The model finds 38.0% and random order 30.0%. In the fairest test, on 2010, the two were nearly level at the top 30%.
- **The success rate alone misleads.** It rose from 4.8% to 52.1%, yet 2010 brought about half of 2009's subscriptions.
- **The last 40% of the list is expensive.** It took about 12 calls per subscription, against 7 for the first 60%.
- **People who said yes recently may deserve more than one call.** Their second and third calls did better than their first.

Names used here and on the dashboard:

- **Said yes recently:** said yes to an earlier campaign and were last contacted within the past 27 days.
- **New people:** never contacted in an earlier campaign.
- **Said no before:** contacted in an earlier campaign but did not say yes.
- **Success rate:** subscriptions ÷ contacts. One contact is one record in the data and can take several calls.
- **Suggested order:** the calling order this study recommends. The code and technical documents call it the "simple rule", and the groups "recent subscribers" and "past refusals".

## The business question

The bank sells term deposits (savings locked away for a fixed period) by phone. How can it get more subscriptions from the calls it can afford to make?

## The data

The [UCI Bank Marketing](https://archive.ics.uci.edu/dataset/222/bank+marketing) file has one row per contact record: who the person is, their history with the bank, how they were called, and whether they subscribed. It has no dates and no customer IDs. The file is in date order, so years were inferred from the sequence of months.

One record can cover several calls: 41,188 records took 105,754 calls and won 4,640 subscriptions.

## How the work was done

1. **Build:** raw text was loaded unchanged, then typed, flagged and split into tables. What is known only after a call is stored separately, so it cannot leak into a model.
2. **Compare fairly:** the success rate changed sharply over time, so groups were compared only with people called in the same month.
3. **Allow for shared days:** people called on one day share that day's luck. Intervals therefore treat whole days, not single people, as the unit.
4. **Test on later data:** models learned from the first 70% of records and were judged once on the last 30%.

## What we found

### 1. The success rate soared, but subscriptions fell by about half

| | Calls | Subscriptions | Success rate | Calls per subscription |
|---|---|---|---|---|
| 2008 (from May) | 77,513 | 1,339 | 4.8% | 57.9 |
| 2009 | 24,320 | 2,228 | 19.5% | 10.9 |
| 2010 (to November) | 3,921 | 1,073 | 52.1% | 3.7 |

![Success rate and subscriptions by year](figures/story_years.png)

2008 used 73% of all calls for 29% of subscriptions. A manager shown only the success rate would call 2010 the best year.

Busier calling days also had lower success rates: each doubling of a day's records went with about 20% lower odds of a yes. The pattern is clear in 2008 and 2009, not in 2010. Weaker lists on big days may explain it.

### 2. History matters most

Compared within the same month, against people never contacted before:

- **People who said yes recently** had 3.9 times the odds of subscribing. In 2010, 77% of them said yes, against 45% of new people. They are 3.3% of records and 19.3% of subscriptions, partly because most were called in good months.
- **People who said no before** had 0.67 times the odds. They look better than new people overall (14.2% against 8.8%), but only because more of them were called in good months.

Mobile had twice the odds of landline (1.98).

**Who says yes most, and why it can mislead.** People aged 65 and over (47.2%), students (31.4%) and retired people (25.2%) top the list. People aged 35 to 54 (8.7%) and blue-collar workers (6.9%) are at the bottom.

![Success rate by age and job](figures/story_groups.png)

Most of the gap is timing. In the months when people aged 65 and over were called, 42.2% of everyone said yes on average, so they were only about 12% above average. Students and retired people were also about 12% above the average for their months. Education and existing loans were of little or no use either.

Interest rates and employment help explain when people said yes, but not who to call, because they changed far more between months than within them.

### 3. A simple calling order did at least as well as the model

The suggested order: **people who said yes recently first, then new people, then people who said no before, with mobile before landline in each group.**

| Part of each month's list called | Random order | Predictive model | Suggested order | Missed by the suggested order |
|---|---|---|---|---|
| 20% | 20.0% | 26.8% | 29.4% | 70.6% |
| 30% | 30.0% | 38.0% | 41.3% | 58.7% |
| 50% | 50.0% | 59.2% | 61.7% | 38.3% |

![Subscribers found](figures/gains.png)

The suggested order saves effort too. Its top 30% took 6.0 calls per subscription, against 8.6 in random order.

**When to stop.** Going down the list, each subscription takes more calls, with a jump after about 60%:

![Calls per subscription in each tenth of the list](figures/story_slices.png)

The last 40% took 41% of the calls and brought 28% of the subscriptions. The jump appears in both 2009 and 2010, but the level does not carry over: the end of the list in 2010 (6.0 calls) was cheaper than the start in 2009 (6.3). So 60% is a place to look, not a fixed cut-off.

The model was also unfit for forecasting: it predicted an 8.6% success rate, and the actual rate was 24.6%. Retraining it monthly did not clearly beat the suggested order either.

I chose the order after seeing every year, which favors it in this table. The model in the table also stopped learning in April 2009. The fairest test gives both the same information: data up to the end of 2009, judged on 2010. There the suggested order found 44.6% of subscribers in the top 30% and the model 43.5%, a gap too small to be sure of. The suggested order is the better choice because it is simpler and needs no retraining, not because it finds many more.

The suggested order does not depend only on people who said yes recently. With them taken off the lists, it still found 35.4% at the top 30%, ahead of random order in all 18 test months.

### 4. Repeat calls to people who said yes recently look promising

In 2009 and 2010, a second or third call to someone who said yes recently brought 41.2 subscriptions per 100 calls. Their first call brought 36.2, and a first call to a new person 11.2. Half of those who did not sign up got a single call; the file does not say why.

## Recommendations

| Priority | Action | Evidence | How to prove it |
|---|---|---|---|
| 1 | Call every list in the suggested order | Strong for calling people who said no before last. "Mobile first" is clear in 2009 and 2010, but not in 2008 alone. Calling people who said yes recently first rests mostly on 2009 and 2010 | Call half of each list in the suggested order and half in random order. About 5 months at 2009 volumes, or 19 if the gain is half as large |
| 2 | Test calling people who said yes recently up to three times | Promising. The bank may have called back those who sounded keenest | Randomly stop after one call or allow three. About 6 months, even if the gain is half as large |
| 3 | Report calls and subscriptions beside the success rate | Direct from the data | No test needed |
| 4 | Test before another mass push | An association only | Compare the results of extra calls on randomly chosen days |
| 5 | Stop after ten calls | Calls after the tenth brought 0.5 subscriptions per 100. The bank made almost none after 2008 | Can be tested with action 2 |

**Break-even:** a part of the list pays if its calls per subscription, times the cost of a call, is less than the value of one deposit. The bank must supply both figures, and should use its latest months.

## What did not hold up

- **Weekday.** Monday looked worse and Wednesday better until calls were grouped by day.
- **Under-35s first.** They did better than ages 35 to 59 among new people in 2009, but worse in 2010.
- **People aged 60 and over.** They looked promising, but the advantage appeared only among retired people.
- **An earlier yes in general.** Everyone who said yes before had been contacted within 27 days, so the finding covers a recent yes only.
- **Economic indicators in the model.** They made its overall ranking worse on later data.

## Limitations

- These are associations. Nobody was randomly assigned a channel, an order or a number of calls.
- The model's fitting stopped early, at the software's default setting. Fitted fully, it finds 38.5% at the top 30% instead of 38.0%, still behind the suggested order.
- The order was chosen after seeing all years. It added almost nothing in 2008, when few people had a history.
- Calling people who said no before last has an exception: 142 of them had been contacted within the past month, yet did better than new people. The group is small.
- Half of the people who said yes recently had been contacted within five days, so a second yes may be part of the same sale. Those contacted 6 to 27 days earlier said yes about as often in 2010 (76.7% against 77.5%), which makes this less likely.
- Everyone in the file was called, so it cannot show who would have subscribed anyway.
- There are no call costs or deposit values, so profit cannot be measured.
- It is one bank during a financial crisis. Years and calling days are inferred.

## See the work

[Evidence review](EVIDENCE_REVIEW.md) · [SQL](../sql) · [Python](../python) · [Model card](model_card.md) · [Data dictionary](data_dictionary.md) · [SQL results](results/sql_results.txt)

*Data: Moro, S., Rita, P., & Cortez, P. (2014). Bank Marketing. UCI Machine Learning Repository. https://doi.org/10.24432/C5K306. CC BY 4.0.*
