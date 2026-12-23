# Dashboard guide

**[Open the live dashboard on Tableau Public](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/Results)**

| Page | Question it answers | Screenshot |
|---|---|---|
| [Results](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/Results) | Did the bank's calling get better? | [View](screenshots/1_results.png) |
| [Who to call](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/Whotocall) | Who should the bank call first, and how many times? | [View](screenshots/2_who_to_call.png) |
| [Calling order](https://public.tableau.com/app/profile/raiyan.hussain.shaik/viz/bank_marketing_17976684522530/Callingorder) | How much does the calling order help? | [View](screenshots/3_calling_order.png) |

The links at the top move between pages, and the switch beside them changes between light and dark mode. Your filter choices carry over.

## Words used

The README, the case study and the dashboard use plainer names than the data files, the code and the technical documents:

| Name | In the files and code | Meaning |
|---|---|---|
| Said yes recently | Recent subscriber | Said yes to an earlier campaign, last contacted within 27 days |
| New people | New person | Never contacted in an earlier campaign |
| Said no before | Past refusal | Contacted in an earlier campaign but did not say yes |
| Contacts | Contact records | One record in the data, which can take several calls |
| Success rate | Response rate | Subscriptions ÷ contacts |
| Suggested order | Simple rule | Recent yes first, then new people, then those who said no; mobiles first in each group |

## Files

`bank_marketing_story.twbx` opens in Tableau Public. A script builds it: `make export` writes the summary files, then `make workbook` builds the workbook. Edit the script rather than the workbook, because `make workbook` overwrites it.

| Page | Data |
|---|---|
| Results | `exports/campaign_monthly.csv` |
| Who to call | `exports/response_segments.csv`, `exports/repeat_calls.csv`, `exports/same_month_odds.csv` |
| Calling order | `exports/call_list_plan.csv`, `../docs/results/list_slices.csv` |

The other files in `exports/` hold model results that are not on the dashboard. All of them are grouped counts, with no row for any one person. The source license (CC BY 4.0) allows sharing with credit.

## Check the numbers

**Results**

| | Contacts | Subscriptions | Success rate | Calls | Calls per subscription |
|---|---|---|---|---|---|
| All | 41,188 | 4,640 | 11.3% | 105,754 | 22.8 |
| 2008 | 27,690 | 1,339 | 4.8% | 77,513 | 57.9 |
| 2009 | 11,440 | 2,228 | 19.5% | 24,320 | 10.9 |
| 2010 | 2,058 | 1,073 | 52.1% | 3,921 | 3.7 |

2008 starts in May and 2010 ends in November. There are no records for September 2008, January and February 2009, or January and February 2010.

**Who to call, 2010**

| | Contacts | Subscriptions | Success rate | Calls per subscription |
|---|---|---|---|---|
| Said yes recently | 648 | 499 | 77% | 2.4 |
| New people | 843 | 378 | 45% | 4.3 |
| Said no before | 567 | 196 | 35% | 5.6 |

Odds of a yes in the same month: said yes recently against new people 3.87, mobile against landline 1.98, said no before against new people 0.67. The dashboard rounds these to one decimal.

Compare groups within one year, never across all years together. Most people who said yes recently were called in years when everyone responded well, so they would look better than they are.

**Calling order** (April 2009 to November 2010, 3,034 subscribers)

| Share of the list called | Suggested order | Predictive model | Random order | Calls per subscription, suggested order |
|---|---|---|---|---|
| 20% | 893 | 813 | 607 | 5.6 |
| 30% | 1,252 | 1,152 | 910 | 6.0 |
| 50% | 1,873 | 1,796 | 1,517 | 6.8 |

The gain of about 340 is 1,252 against 910. It has a 95% range of about 300 to 365: the share the order found (39.9% to 42.0%, `docs/model/model_vs_rule.csv`) minus 30%, times 3,034 subscribers.

## Publish a new version

1. Run `make export` and `make workbook`, then open the workbook in Tableau Public on the **Results** page, in light mode.
2. Choose **File > Save to Tableau Public As** and use the existing name, so the links keep working. This makes the workbook and its data public.
3. Keep **tabs turned off** in the site's settings: they list every chart, even hidden ones.
4. Try the page links, the switch and every filter on the live page. A fault can appear there that the app does not show.
5. Replace the pictures in `screenshots/`.
