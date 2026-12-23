# Evidence review: what can and cannot be backed

Every finding and recommendation was tested again on 2026-12-19. The headline numbers were first recomputed from the raw file with separate code, and all matched. The harder questions then changed several conclusions.

**No experiment was run, so nothing here proves cause.** "Backed" means the pattern is clear in the data, within the same month, after allowing for calls made on the same day.

## Findings

| Finding | Evidence | Grade |
|---|---|---|
| Response rose from 4.8% to 52.1% while calls fell from 77,513 to 3,921 | Direct count (SQL 01, 10) | **Backed** |
| 2010 won about half of 2009's subscriptions | 1,073 of 2,228 (48%); 1,073 of 2,140 (50%) over the same months, March to November (SQL 12a) | **Backed, reworded.** "Fewer than half" relied on 2010 having no December |
| Past subscribers respond best | Odds ratio 3.87, and clear in both 2009 and 2010 | **Backed, with a limit.** All were last contacted within 27 days, half within 5 (SQL 12b). It says nothing about customers who subscribed long ago. Recency may explain part of it, but past subscribers still had 2.28 times the odds of recent refusals |
| Past refusals respond worse than new contacts | Odds ratio 0.67; 14.2% against 18.9% for new contacts in the same months (SQL 12d) | **Backed, with an exception.** The 142 who refused within the previous month (2009-2010) did better than new contacts: 51.4% yes, odds ratio 1.87 (1.26 to 2.65). Days since contact are unknown for the other refusals |
| Mobile beats landline | Odds ratio 1.98, and 1.88 within the same history. Not clear in 2008 alone | **Backed** as a pattern. The bank did not choose channels at random |
| The rule beats random order | 41.3% of subscribers in the top 30%, against 30.0%. Ahead in all 18 test months, and still ahead without recent subscribers (35.4%) | **Backed** |
| The rule does at least as well as the model | Full test: 41.3% against 38.0%, but the rule has hindsight and the model stopped learning in April 2009. 2010 only, both using data up to 2009: 44.6% against 43.5%, a borderline gap of 1.0 points (0.1 to 2.4) | **Backed as "at least as well",** not as a clear win. "Refusals last" and "mobile first" alone lose to the model at the top 30% (35.5%) |
| The last 40% of the list takes far more calls per subscription | 12.3 against 7.0 for the first 60%. The jump appears in both 2009 and 2010. Added on 2026-12-20, after seeing the data | **Pattern only.** The bank chose how many calls each person got, and the level changes every year |
| People aged 65 and over, students and retired people respond best | 47.2%, 31.4% and 25.2%, but only about 12% above everyone called in the same months. Same-month odds ratios of 1.23 to 1.28 | **Backed, and small.** Mostly timing, so not a reason to call first |
| The model cannot forecast volume | Predicted 8.6%, actual 24.6% | **Backed** |
| Later calls to past subscribers pay off | 41.2 per 100 on calls two and three, 36.2 on the first (2009-2010) | **Pattern only.** The bank may have called back the keenest |
| Busy calling days had lower response | About 20% lower odds per doubling in 2008 and 2009, not in 2010. Days are inferred | **Pattern only** |

## Removed or corrected

| Earlier statement | Why |
|---|---|
| Put under-35s first among new contacts | Reversed in 2010: odds ratio 1.43 in 2009, 0.70 in 2010 (0.52 to 0.94) |
| The over-60s effect is really about retirement | Overstated. The advantage appeared only among retired people, but the groups are small (486 and 261) |
| The bank gave up early on past subscribers | 50.3% of those who did not subscribe were called once, against 47.2% of everyone else. The file does not say why calls stopped |
| Limit calls to ten, as a saving | The bank had already nearly stopped: 97% of calls after the tenth were in 2008 (SQL 12c) |
| 2010 fell *because* the bank made fewer calls | Fewer calls and fewer subscriptions happened together. More calls might have reached weaker prospects |
| In 2010 the rule found 44.6% and the model 37.7%, "the fairest test" | Not fair: the rule drew on data to the end of 2009, the model only to April 2009. With the same data the model finds 43.5% |
| "People" on the dashboards | The file has contact records and no customer IDs, so one person may appear more than once |

## Accuracy check, 2026-12-23

The published numbers were recounted from the raw file with separate code, and the project was rebuilt from a fresh copy. The counts and result files matched. The main recounts are saved in [`tests/test_published_numbers.py`](../tests/test_published_numbers.py). Corrections:

| Earlier statement | Why it changed |
|---|---|
| "Over-65s" | The group includes 44 people aged exactly 65. Now "aged 65 and over" |
| "Past subscribers" on the dashboards | All were last contacted within 27 days. Now "recent subscribers" |
| "Mostly called in months when 42% said yes" | 42% is the average for their months, not what most months looked like |
| Training records support "mobile first" (1.04 to 1.64) | That range treated calls on one day as unrelated. By calling day it is 0.98 to 1.77: borderline |
| The model finds 38.0% | Correct as fitted, but fitting stopped early. Fitted fully it finds 38.5% ([model card](model_card.md#fitting-stopped-early)) |

## Recommendations

| Action | Status |
|---|---|
| Report calls and subscriptions beside the response rate | **Do it.** Needs no test |
| Call recent subscribers first, past refusals last, mobile before landline | **Best supported option.** Test against random order before a full rollout |
| Allow up to three calls to recent subscribers | **Test only** |
| Test before another mass push | **Sensible caution,** resting on a pattern |
| Ten-call limit | **Keep as a guardrail.** Little left to save |
| Use the model, or target by age, job or weekday | **Do not** |

Test lengths are planning estimates. They assume 2009 volumes or past group sizes, and a gain as large as, or half as large as, the one seen. The real gain is unknown.

## What the data cannot answer

- **Why response rose.** With 2008's mix of history and channel, 2010 would still have had 37.0% response (SQL 12f), so lists explain only part. Interest rates and everything else changed over the same months and cannot be separated.
- **Whether a past subscriber's new yes is extra business.** With a median of five days since the last contact, it may be part of the same sale. Response was similar 6 to 27 days after the last contact (SQL 12h), which makes that less likely but does not rule it out.
- **Who would have subscribed without a call.** Everyone in the file was called.
- **Profit.** There are no call costs or deposit values.

## Ideas tried in this review

Kept: same-month year comparison, the rule without hindsight, days since last contact. Rejected: under-35s first, ten-call limit as a saving.

Results: [`docs/evidence/`](evidence), [`docs/results/sql_results.txt`](results/sql_results.txt), `sql/analysis/12_evidence_review.sql`, `python/analysis/evidence_review.py`.
