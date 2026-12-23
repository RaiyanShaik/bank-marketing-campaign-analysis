# Dashboard guide

Three pages in `bank_marketing.twbx`, which opens in Tableau Public. `make export` creates the summary files in `exports/`, and `make workbook` builds the workbook from them. The files hold grouped counts only, with no row for any one person. The source license (CC BY 4.0) allows sharing with credit.

**Redesign, not yet published:** `bank_marketing_story.twbx` tells the same story in plainer words, on three pages: Results, Who to call and Calling order. Each page has a light and a dark version, joined by a switch at the top. `make story-workbook` builds it, and the original workbook stays as it is.

**Status:** built by script, opened in Tableau Public 2026.3.2 and compared with the check numbers below. **[Live on Tableau Public](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ExecutiveOverview)**; screenshots are in `screenshots/`.

| Page | Question it answers | Screenshot |
|---|---|---|
| [Executive Overview](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ExecutiveOverview) | Did the campaigns improve, or only the response rate? | [View](screenshots/1_overview.png) |
| [Response Drivers](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ResponseDrivers) | Who says yes, and how many calls does it take? | [View](screenshots/2_drivers.png) |
| [Predictive Targeting](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/PredictiveTargeting) | Who should be called first, and how many subscribers are missed? | [View](screenshots/3_targeting.png) |

Just want to look? Use the links above. The rest of this page is for rebuilding the charts.

## Building it by hand

The workbook already contains everything below. These steps explain how each chart works, or let you rebuild it yourself.

1. Open Tableau Public. Under **Connect**, choose **Text file** and open `campaign_monthly.csv`.
2. Add each other file with **Data > New Data Source**. Keep them separate: do not join them.
3. Check that `period` has a calendar icon (a date). If not, click the icon and choose **Date**.
4. Rates must be calculated from totals. **Never average a rate column.**

Colors: recent subscriber blue `#257de0`, new person orange `#f47230`, past refusal green `#00b894`. Keep them the same on every page.

## Page 1: Executive Overview

**Question:** are we getting better at selling, or just calling fewer people?
**File:** `campaign_monthly.csv`

| Calculated field | Formula |
|---|---|
| Response rate | `SUM([subscriptions]) / SUM([records])` |
| Calls per subscription | `SUM([calls]) / SUM([subscriptions])` |

| Sheet | How to build it |
|---|---|
| Four headline numbers | One sheet each: drag the measure to **Text**. Calls, subscriptions, response rate, calls per subscription |
| Monthly trend | `period` on Columns as a continuous **Month** (green, "May 2015" style). On Rows, put `calls`, `subscriptions` and Response rate, giving three stacked charts. Bars for the first two, a line for the third. Do not put two scales on one chart |
| Year table | `year` on Rows (as a dimension); the four measures as text |

**Filters:** `year`, `history`, `channel`. For each, choose **Apply to Worksheets > All Using This Data Source**.

**Check your numbers**

| | Calls | Subscriptions | Response rate | Calls per subscription |
|---|---|---|---|---|
| All | 105,754 | 4,640 | 11.3% | 22.8 |
| 2008 | 77,513 | 1,339 | 4.8% | 57.9 |
| 2009 | 24,320 | 2,228 | 19.5% | 10.9 |
| 2010 | 3,921 | 1,073 | 52.1% | 3.7 |

**Title:** Response soared, but 2010 won about half of 2009's subscriptions
**Caption:** 2008 starts in May and 2010 ends in November. There are no records for September 2008, January and February 2009, or January and February 2010. Response rate = subscriptions ÷ contact records. One record can cover several calls.

## Page 2: Response Drivers

**Question:** who should we call, how many of them are there, and how many times should we try?

| Sheet | File | How to build it |
|---|---|---|
| Who says yes more often | `same_month_odds.csv` | `comparison` on Rows, `month_odds_ratio` on Columns, mark type **Circle**, color by `still_clear`. Reference line at 1. Put `day_ci_low` and `day_ci_high` in the tooltip. Sort by odds ratio |
| Yes per 100 calls | `repeat_calls.csv` | `call_number` on Columns, `100 * SUM([subscriptions]) / SUM([calls])` on Rows, lines colored by `history`. Filter `year` to 2009 and 2010 |
| Share of contacts, Share of subscriptions, Calls needed per subscription | `response_segments.csv` | Three sheets. Filter `segment_type` = Contact history. `segment` on Rows; on Columns use `record_share`, `subscription_share`, and `SUM([calls]) / SUM([subscriptions])`. One single-value `year` filter moves all three, starting with 2010 |

**Check your numbers**

- Odds ratios: recent subscribers 3.87, mobile 1.98, past refusals 0.67.
- Yes per 100 calls to recent subscribers: 36.2, 41.4, 40.7, then 23.2 for four or more.

| Recent subscribers | Share of contacts | Share of subscriptions | Calls per subscription |
|---|---|---|---|
| 2009 | 6% | 18% | 3.1 |
| 2010 | 31% | 47% | 2.4 |

**Title:** Recent subscribers respond best, but they are a minority of contacts

**Never compare groups across all years together.** Recent subscribers would look better than they are (3% of contacts, 19% of subscriptions), because most were called in years when everyone responded well.

## Page 3: Predictive Targeting

**Question:** if we can only call part of the list, what do we win and what do we miss?
**Files:** `call_list_plan.csv`, `targeting_gains.csv`, `targeting_deciles.csv`, `calibration.csv`. Test period only: April 2009 to November 2010.

| Sheet | How to build it |
|---|---|
| Five headline numbers | `call_list_plan.csv`, filtered to Simple rule. One sheet each: people called, subscribers reached, subscribers missed, more than random order, calls per yes |
| Subscribers reached by each order | `call_list_plan.csv`: `approach` on Rows, `subscribers_reached` on Columns. One single-value `list_called` filter (20%, 30%, 50%) moves this chart and the five numbers |
| Subscribers found | `targeting_gains.csv`: `share_called` on Columns and `recall` on Rows, both as **Dimension** and continuous. Lines colored by `approach`. |
| Lift by tenth of the list | `targeting_deciles.csv`: `step` on Columns, `lift` on Rows, bars. Single-value `approach` filter without "All". Reference line at 1 |
| Forecast check | `calibration.csv`: `mean_predicted` on Columns, `actual_rate` on Rows, circles, 0 to 60% on both axes |
| What to do | A text box with the recommended order, the two tests, and why not to use the model |

**Check your numbers** (simple rule)

| List called | Contacts | Reached | Missed | More than random | Calls per yes |
|---|---|---|---|---|---|
| 20% | 2,471 | 893 | 2,141 | 286 | 5.6 |
| 30% | 3,707 | 1,252 | 1,782 | 342 | 6.0 |
| 50% | 6,178 | 1,873 | 1,161 | 356 | 6.8 |

At 30%, the model reaches 1,152 and random order 910. Random order needs 8.6 calls per yes at every size. The gain of 342 is the difference between two rounded counts (1,252 and 910); before rounding it is 341.5. It has a 95% interval of about 300 to 365: the rule's share found (39.9% to 42.0%, `docs/model/model_vs_rule.csv`) minus 30%, times 3,034 subscribers.

**Title:** Calling the best 30% of the list first reaches about 340 more subscribers than random order

## Finish and publish

1. Each page is its own **Dashboard**, size 1200 × 800, with its title at the top, its caption at the bottom, and the source: *Moro, Rita & Cortez (2014), UCI Bank Marketing, CC BY 4.0.*
2. Click each filter once and check that every chart on the page responds.
3. After publishing, click the filters again on the live page. A fault can appear there that the app does not show.
4. Edit the workbook in Tableau only after the last `make workbook`, which overwrites it.
5. Save with **File > Save to Tableau Public**. This makes the workbook and its data public. Open the Executive Overview page first, so the site starts there. Keep **tabs turned off** in the site's settings: they list all 22 charts, even hidden ones. The buttons at the top of each page move between the three pages.
6. Save a screenshot of each page in `screenshots/` as `1_overview.png`, `2_drivers.png` and `3_targeting.png`.
