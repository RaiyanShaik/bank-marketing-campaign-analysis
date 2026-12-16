# PROJECT_LOG.md

## Day 1: 2026-12-14
- Repo scaffold created.
- `db-up` tested: PostgreSQL 16.16 starts and answers. `make setup` tested: 11 chosen libraries, 57 packages pinned in `requirements.txt`. `python/check_setup.py` connects to PostgreSQL; other Makefile targets are placeholders that fail on purpose.

## Day 2: 2026-12-16
- Built the loader, the raw, staging and analytics layers, 14 SQL data checks and nine SQL analyses.
- Executed: load reconciles to 41,188 rows and 4,640 subscriptions; `make validate` 14 of 14 checks passed; `make test` 17 passed. Deleting one row inside an uncommitted transaction made validation fail as intended. A full rebuild gave identical analysis results.
- Decisions: 12 duplicate rows flagged, not deleted. 4,110 rows with `pdays = 999` despite earlier contacts are flagged. Segments need at least 100 contacts. Added period-adjusted lift because response differs so much by period.
- `analytics.model_scores` is not created yet; the Day 3 model will write it.
- Day 3 watch-outs: the response rate shifts from 4.8% (2008) to 52.1% (2010), so a time-based split trains and tests on very different periods. Use `is_previously_contacted`, not `pdays`, to identify earlier contact.

### Day 2 follow-up: significance review
- **Correction:** the first README said much of the cellular advantage was timing and that comparable months split three to two. The 100-contact minimum had hidden most months. With months of at least 10 contacts per channel, cellular led in 19 of 22, and the same-month odds ratio is 1.98.
- Added `python/analysis/significance.py`: 12 same-month comparisons with Holm correction, and a logistic regression. Six tests added; `make test` now passes 23.
- Every query now states the marketing decision it informs. Queries 3 and 7 are background only.
- The regression leaves out 3 records with `credit_default = yes`: none subscribed, so no odds ratio can be estimated.
