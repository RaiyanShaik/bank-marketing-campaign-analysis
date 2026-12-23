# Python guide

**Short on time?** Open [`evidence_review.py`](analysis/evidence_review.py) (re-testing the findings) and [`evaluation.py`](modeling/evaluation.py) (measuring who a call list finds, with honest uncertainty).

## Analysis

| File | Question it answers | Results |
|---|---|---|
| [`eda.py`](analysis/eda.py) | What is in each column, and which traits go with subscribing? | [profile](../docs/results/data_profile.csv), [traits](../docs/results/trait_associations.csv), [groups](../docs/results/group_differences.csv) |
| [`significance.py`](analysis/significance.py) | Are the SQL findings real, within the same month? | [same-month comparisons](../docs/results/same_month_comparisons.csv), [regression](../docs/results/adjusted_odds_ratios.csv) |
| [`campaign_efficiency.py`](analysis/campaign_efficiency.py) | Do the findings hold when calls on the same day are grouped, and how would the rule be tested? | [calling days](../docs/results/calling_day_check.csv), [test plan](../docs/results/rule_test_plan.csv) |
| [`audience_insights.py`](analysis/audience_insights.py) | Does age help, and are repeat calls worth it? | [repeat calls](../docs/results/repeat_calls.csv), [effort saved](../docs/results/rule_effort.csv) |
| [`evidence_review.py`](analysis/evidence_review.py) | Do the conclusions survive a second, harder look? | [evidence](../docs/evidence) |
| [`story.py`](analysis/story.py) | Who says yes most, when should the bank stop calling, and the story charts | [groups](../docs/results/group_ranking.csv), [list](../docs/results/list_slices.csv), [years](../docs/results/history_by_year.csv) |
| [`export_tableau.py`](analysis/export_tableau.py) | Writes the small files behind the dashboards | [exports](../tableau/exports) |
| [`build_workbook.py`](analysis/build_workbook.py) | Builds the Tableau workbook from those files | [workbook](../tableau/bank_marketing.twbx) |
| [`build_story_workbook.py`](analysis/build_story_workbook.py) | Builds the redesigned workbook, with light and dark pages | [workbook](../tableau/bank_marketing_story.twbx) |

## Model

| File | What it does |
|---|---|
| [`model_features.py`](features/model_features.py) | Chooses the inputs, bans anything known only after a call, and splits the records by time |
| [`calling_days.py`](features/calling_days.py) | Works out which records belong to the same calling day |
| [`select_model.py`](modeling/select_model.py) | Picks the model using the earlier records only |
| [`train.py`](modeling/train.py) | Trains it, tests it on later records, and compares it with the simple rule |
| [`evaluation.py`](modeling/evaluation.py) | Measures ranking, subscribers found, and uncertainty |
| [`figures.py`](modeling/figures.py) | Draws the charts |

Results are in [`docs/model/`](../docs/model), and the [model card](../docs/model_card.md) explains them.

## Setup files

[`load_raw.py`](ingestion/load_raw.py) loads the source file, [`config.py`](config.py) holds shared settings, and [`check_setup.py`](check_setup.py) tests the installation. Run everything with the `make` commands in the [main README](../README.md#run-it).
