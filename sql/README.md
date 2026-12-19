# SQL guide

The SQL runs in four steps: load the raw file, clean it, check it, then answer questions. All answers are saved in [`sql_results.txt`](../docs/results/sql_results.txt), under the same numbers as the files.

**Short on time?** Open [05](analysis/05_channel_by_period.sql) (comparing groups fairly across changing months), [06](analysis/06_contact_count.sql) (response per call) and [12](analysis/12_evidence_review.sql) (re-testing the findings).

## Analysis: one business question per file

| File | Question | Answer |
|---|---|---|
| [01](analysis/01_response_by_period.sql) | How many contacts and subscriptions were there? | 41,188 contacts and 4,640 subscriptions. Response rose from 4.8% in 2008 to 52.1% in 2010 |
| [02](analysis/02_job_education_response.sql) | Which jobs and education levels respond most? | Students and retired people, but most of their lead disappears within the same month |
| [03](analysis/03_month_over_month.sql) | How did volume and response change each month? | Big swings, and some months are too small to trust |
| [04](analysis/04_previous_outcome.sql) | Do people who said yes before say yes again? | Yes: they respond best of all groups |
| [05](analysis/05_channel_by_period.sql) | Mobile or landline? | Mobile, even within the same month |
| [06](analysis/06_contact_count.sql) | When do extra calls stop paying off? | Calls after the tenth brought 0.5 subscriptions per 100 |
| [07](analysis/07_economic_quartiles.sql) | How does response vary with the economy? | Background only: a bank cannot set interest rates |
| [08](analysis/08_segment_lift.sql) | Which groups stand out after allowing for timing? | Past subscribers, by a wide margin |
| [09](analysis/09_unknown_values.sql) | Does missing information matter? | Mostly for credit default, unknown in 21% of records |
| [10](analysis/10_calls_per_subscription.sql) | What did each subscription cost in calls? | 57.9 calls in 2008, 10.9 in 2009 and 3.7 in 2010 |
| [11](analysis/11_audience_and_repeat_calls.sql) | Is another call to the same person worth it? | Promising for past subscribers: 41.2 yes per 100 on calls two and three |
| [12](analysis/12_evidence_review.sql) | Do the findings survive harder questions? | Most do. The [evidence review](../docs/EVIDENCE_REVIEW.md) lists those that did not |

"Past subscribers" here are the "recent subscribers" of the case study: all were last contacted within 27 days.

## Building the data

| Step | File | What it does |
|---|---|---|
| Load | [`schema/01_raw.sql`](schema/01_raw.sql) | Holds the source file unchanged, as text |
| Clean | [`transformations/01_staging.sql`](transformations/01_staging.sql) | Sets real types, works out the year, flags unknown and duplicate rows |
| Model | [`transformations/02_facts.sql`](transformations/02_facts.sql) | Separates what is known before a call from what is known only after it |
| Summarize | [`transformations/03_marts.sql`](transformations/03_marts.sql) | Builds small summary tables for analysis |
| Check | [`validation/01_checks.sql`](validation/01_checks.sql) | Runs 14 data checks and stops if any fails |
| Scores | [`schema/02_model_scores.sql`](schema/02_model_scores.sql) | Holds the model's scores for the test period |
