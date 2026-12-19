# Data dictionary

Source definitions come from `bank-additional-names.txt`, delivered with the data. The UCI web page describes an older version of the file with different columns.

**Grain:** one row is one contact record. There is no customer ID, so records cannot be linked to the same person.

## Source columns

| Source name | Database name | Type | Meaning | Known before the call? |
|---|---|---|---|---|
| `age` | `age` | integer | Age in years (17–98) | Yes |
| `job` | `job` | text | Type of job | Yes |
| `marital` | `marital` | text | Marital status; "divorced" includes widowed | Yes |
| `education` | `education` | text | Education level | Yes |
| `default` | `credit_default` | text | Has credit in default? Renamed because `DEFAULT` is reserved in SQL | Yes |
| `housing` | `housing` | text | Has a housing loan? | Yes |
| `loan` | `loan` | text | Has a personal loan? | Yes |
| `contact` | `contact` | text | Channel of the last contact: cellular or telephone | Yes, once the call is planned |
| `month` | `contact_month` | integer | Month of the last contact (1–12) | Yes, once the call is planned |
| `day_of_week` | `day_of_week` | text | Weekday of the last contact | Yes, once the call is planned |
| `duration` | `duration` | integer | Length of the last call in seconds | **No** |
| `campaign` | `campaign` | integer | Contacts made in this campaign, including the last one | **No** (final count) |
| `pdays` | `pdays` | integer | Days since contact in an earlier campaign; 999 stored as NULL | Yes |
| `previous` | `previous` | integer | Contacts before this campaign | Yes |
| `poutcome` | `poutcome` | text | Outcome of the previous campaign | Yes |
| `emp.var.rate` | `emp_var_rate` | numeric | Employment variation rate, quarterly | Yes |
| `cons.price.idx` | `cons_price_idx` | numeric | Consumer price index, monthly | Yes |
| `cons.conf.idx` | `cons_conf_idx` | numeric | Consumer confidence index, monthly | Yes |
| `euribor3m` | `euribor3m` | numeric | Euribor 3-month rate, daily | Yes |
| `nr.employed` | `nr_employed` | numeric | Number of employees, quarterly | Yes |
| `y` | `subscribed` | 0/1 | Subscribed to a term deposit | **No** (the target) |

`duration`, `campaign` and `subscribed` are stored only in `analytics.fct_campaign_outcomes`, so a query on the contacts table cannot use them by accident.

## Derived columns

| Column | Rule |
|---|---|
| `contact_id` | Row position in the source file. The file is in date order, so this is also time order. |
| `contact_year` | Starts at 2008 and goes up by one each time the month number falls from one row to the next (twice in the file). Check: all 26 year-months have exactly one price index value, and none is shared. |
| `period_month` | First day of the inferred month. Used as the campaign period, because the source has no campaign ID. |
| `is_previously_contacted` | `previous > 0` |
| `is_pdays_inconsistent` | `pdays` is 999 although `previous > 0`: 4,110 rows, all with previous outcome "failure". The source says 999 means "never contacted", which cannot be true for these rows. |
| `is_duplicate` | All 21 source columns repeat an earlier row: 12 rows. Flagged, not deleted, because without a customer ID they may be different people. |
| `is_*_unknown` | The source value is `unknown` |
| `age_band` | 17-24, 25-34, 35-44, 45-54, 55-64, 65+ |

## Metrics

| Metric | Definition |
|---|---|
| Response rate | Subscriptions ÷ contact records |
| Lift | Segment response rate ÷ overall response rate |
| Period-adjusted lift | Actual subscriptions ÷ subscriptions expected if each contact had responded at the average rate of its own month |
| Minimum support | At least 100 contacts |

**Reading period-adjusted lift:** 1.00 means average for the months in which the segment was contacted. It has a ceiling: when half of a month's contacts subscribe, no segment can exceed about 2 in that month. It therefore understates groups contacted mostly in high-response months. It shows association, not cause.

## Tables

| Table | Grain |
|---|---|
| `raw.raw_bank_marketing` | Source row, all text |
| `staging.stg_bank_marketing` | Contact record, typed and flagged |
| `analytics.fct_campaign_contacts` | Contact record, pre-contact information only |
| `analytics.fct_campaign_outcomes` | Contact record, information known after the call |
| `analytics.mart_campaign_performance` | Period × channel |
| `analytics.mart_customer_response` | Segment type × segment value. Contacts repeat across segment types, so never add across types. |
| `analytics.model_scores` | Contact record, test period only (12,357 rows). Written by `make model`. |

## `analytics.model_scores`

| Column | Meaning |
|---|---|
| `contact_id` | Joins one-to-one to the facts |
| `model_name` | The model chosen on training rows |
| `score` | Predicted chance of subscribing. Use it for order only: it is far too low as a probability. |
| `month_decile` | Place in that month's list by model score, 1 = call first |
| `rule_decile` | The same, by the simple rule |
| `above_threshold` | Score at or above the best-F1 threshold from training |

Tied scores are placed at random with a fixed seed. This matters for the rule, which has only six levels, so counts by `rule_decile` differ slightly from the exact expected values in `docs/model/deciles.csv`.

## Model metrics

| Metric | Definition |
|---|---|
| Same-month AUC | Chance that a subscriber is ranked above a non-subscriber from the same month; 0.5 is chance |
| Share found (recall, capture) | Subscribers among the people called ÷ all subscribers |
| Brier score | Average squared gap between prediction and outcome; lower is better |
| Cramér's V | Strength of a link, 0 to 1, corrected for chance. The same-month version averages over months. |
| Calls per subscription | All calls made ÷ subscriptions, including calls to people who said no. Calls are the sum of `campaign`. |
| Calling day | Inferred: an unbroken run of one weekday within a month (488 found). The source has no dates, so this is approximate. Used for intervals, never as a model input. |
