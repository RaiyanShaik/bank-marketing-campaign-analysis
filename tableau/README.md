# Dashboard guide

Three pages in `bank_marketing.twbx`, which opens in Tableau Public. `make export` creates the summary files in `exports/`, and `make workbook` builds the workbook from them. The files hold grouped counts only, with no row for any one person. The source license (CC BY 4.0) allows sharing with credit.

**Status:** built by script, opened in Tableau Public 2026.3.2 and compared with the check numbers below. **[Live on Tableau Public](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/ExecutiveOverview)**; screenshots are in `screenshots/`.

## Building it by hand

The workbook already contains everything below. These steps explain how each chart works, or let you rebuild it yourself.

1. Open Tableau Public. Under **Connect**, choose **Text file** and open `campaign_monthly.csv`.
2. Add each other file with **Data > New Data Source**. Keep them separate: do not join them.
3. Check that `period` has a calendar icon (a date). If not, click the icon and choose **Date**.
4. Rates must be calculated from totals. **Never average a rate column.**

Colors: past subscriber blue `#257de0`, new person orange `#f47230`, past refusal green `#00b894`. Keep them the same on every page.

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

**Title:** Response soared, but 2010 won fewer than half of 2009's subscriptions
**Caption:** 2008 starts in May and 2010 ends in November. There are no records for September 2008, January and February 2009, or January and February 2010. Response rate = subscriptions ÷ contact records. One record can cover several calls.

## Page 2: Response Drivers

**Question:** who should we call, how, and how many times?

| Sheet | File | How to build it |
|---|---|---|
| What matters within the same month | `same_month_odds.csv` | `comparison` on Rows, `month_odds_ratio` on Columns, mark type **Circle**, color by `still_clear`. Add a constant reference line at 1. Put `day_ci_low` and `day_ci_high` in the tooltip. Sort by odds ratio |
| Calls per subscription by history | `response_segments.csv` | Filter `segment_type` = Contact history. `segment` on Rows, `SUM([calls]) / SUM([subscriptions])` on Columns, bars. Filter `year` to one year, starting with 2010 |
| Are repeat calls worth it? | `repeat_calls.csv` | `call_number` on Columns, `100 * SUM([subscriptions]) / SUM([calls])` on Rows, lines colored by `history`. Filter `year` to 2009 and 2010 |
| Age among new people | `response_segments.csv` | Filter `segment_type` = Age (new people only). `segment` on Rows, `SUM([subscriptions]) / SUM([expected_subscriptions])` on Columns. Reference line at 1 |

**Check your numbers**

- Odds ratios: past subscribers 3.87, mobile 1.98, past refusals 0.67.
- Calls per subscription in 2010: past subscriber 2.4, new person 4.3, past refusal 5.6.
- Yes per 100 calls to past subscribers, 2009 and 2010: 36.2, 41.4, 40.7, then 23.2 for four or more.
- Age index, all years: under 35 1.08, 35 to 59 0.93, 60 and over 1.12.

**Title:** Past subscribers come first, and deserve more than one call
**Caption:** Odds ratios compare people contacted in the same month; above 1 means more likely to subscribe. The age index divides actual subscriptions by those expected at each month's average rate. The 60 and over result mostly reflects retired people. These are associations, not proof of cause.

Do not show calls per subscription for all years together: past refusals then look better than new people only because more of them were called in good months.

## Page 3: Predictive Targeting

**Question:** if we can only call part of the list, how many subscribers do we miss?
**Files:** `targeting_gains.csv`, `targeting_deciles.csv`, `calibration.csv`. Test period only: April 2009 to November 2010.

| Sheet | How to build it |
|---|---|
| Subscribers found | `targeting_gains.csv`: `share_called` on Columns and `recall` on Rows, both as **Dimension** and continuous. Lines colored by `approach`. Filter out Rule with age |
| Lift by tenth of the list | `targeting_deciles.csv`: `step` on Columns (discrete), `lift` on Rows, bars. Filter `approach` as a single-value list. Reference line at 1 |
| Precision against recall | `targeting_gains.csv`: `recall` on Columns, `precision` on Rows, both as **Dimension**, lines colored by `approach` |
| Can we trust the forecast? | `calibration.csv`: `mean_predicted` on Columns, `actual_rate` on Rows, both as **Dimension**, circles. Use the same 0 to 60% range on both axes |

**Check your numbers**

| Part of list called | Random | Model | Simple rule |
|---|---|---|---|
| 20% | 20.0% | 26.8% | 29.4% |
| 30% | 30.0% | 38.0% | 41.2% |
| 50% | 50.0% | 59.2% | 61.7% |

**Title:** A simple calling rule did at least as well as the model
**Caption:** The rule: past subscribers first, past refusals last, mobile before landline. It was written after seeing all years, which favors it. The model predicted 8.6% response and the actual rate was 24.6%, so use it for order, never for forecasts.

## Finish and publish

1. Each page is its own **Dashboard**, size 1200 × 800, with its title at the top, its caption at the bottom, and the source: *Moro, Rita & Cortez (2014), UCI Bank Marketing, CC BY 4.0.*
2. Click each filter once and check that every chart on the page responds.
3. After publishing, click the filters again on the live page. A fault can appear there that the app does not show.
4. Edit the workbook in Tableau only after the last `make workbook`, which overwrites it.
5. Save with **File > Save to Tableau Public**. This makes the workbook and its data public.
6. Save a screenshot of each page in `screenshots/` as `1_overview.png`, `2_drivers.png` and `3_targeting.png`.
