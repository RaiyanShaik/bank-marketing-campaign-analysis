# Documents and results

## Read

| Document | Read it for |
|---|---|
| [Case study](CASE_STUDY.md) | The full story: question, method, findings and recommendations. **Start here** |
| [Evidence review](EVIDENCE_REVIEW.md) | How well each claim is backed, and what was withdrawn |
| [Model card](model_card.md) | How the model was built and tested, and why not to use it |
| [Data dictionary](data_dictionary.md) | What each column and metric means |
| [Project log](PROJECT_LOG.md) | Working notes: what was done each day, and why |

## Check a number

| Folder | What it holds |
|---|---|
| [`results/`](results) | Answers from the SQL files ([`sql_results.txt`](results/sql_results.txt)) and the statistical tests |
| [`evidence/`](evidence) | The second look at each conclusion |
| [`model/`](model) | Model selection, test results and drift |
| [`figures/`](figures) | Charts used in the documents |

### Files in `results/`

| File | Question it answers |
|---|---|
| [`sql_results.txt`](results/sql_results.txt) | What did every SQL file return? |
| [`same_month_comparisons.csv`](results/same_month_comparisons.csv) | Which groups respond better within the same month? |
| [`calling_day_check.csv`](results/calling_day_check.csv) | Do those differences hold when calls on the same day are grouped? |
| [`weekday_check.csv`](results/weekday_check.csv) | Does the day of the week matter? |
| [`daily_volume.csv`](results/daily_volume.csv) | Do busier calling days get lower response? |
| [`repeat_calls.csv`](results/repeat_calls.csv) | Are second and third calls worth making? |
| [`history_by_year.csv`](results/history_by_year.csv) | How did results change by year and history with the bank? |
| [`group_ranking.csv`](results/group_ranking.csv) | Which ages and jobs say yes most, and how much of it is timing? |
| [`list_slices.csv`](results/list_slices.csv) | Where on the list does a yes start to take far more calls? |
| [`rule_effort.csv`](results/rule_effort.csv) | Does the calling rule save calls? |
| [`rule_test_plan.csv`](results/rule_test_plan.csv) | How long would it take to test the rule? |
| [`idea_test_plans.csv`](results/idea_test_plans.csv) | How long would it take to test the follow-up ideas? |
| [`new_people_by_age.csv`](results/new_people_by_age.csv), [`rule_with_age.csv`](results/rule_with_age.csv), [`age_checks.csv`](results/age_checks.csv) | Does age help? (Looked at, then withdrawn) |
| [`group_differences.csv`](results/group_differences.csv), [`trait_associations.csv`](results/trait_associations.csv) | How strongly does each trait go with subscribing? |
| [`adjusted_odds_ratios.csv`](results/adjusted_odds_ratios.csv) | What does each trait add once the others are considered? |
| [`data_profile.csv`](results/data_profile.csv) | What is missing or unusual in each column? |

**One name to know:** "past subscriber" in the files and dashboards is the same group as "recent subscribers" in the case study. All of them were last contacted within 27 days.
