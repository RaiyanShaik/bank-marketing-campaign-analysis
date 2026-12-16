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
