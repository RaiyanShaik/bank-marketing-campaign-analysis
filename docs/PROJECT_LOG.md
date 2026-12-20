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

### Day 2 follow-up: call cap
- Added queries 6c (subscriptions per 100 calls, by call number) and 6d (calls saved and subscriptions missed under a cap of 3, 5 or 10). These are fairer than 6b, where people who subscribe early leave the list and make high call counts look worse.
- Calls after the tenth brought 0.5 subscriptions per 100 (27 from 5,386 calls). The drop also appears in 2009-2010 (2.1 against 13.0 for first calls), but on only 144 calls.
- Calls 4 to 10 still brought 6.7 per 100 in 2009-2010, so a tight cap would cost subscriptions when demand is strong.
- Three tests added; `make test` passes 26.

## Day 3: 2026-12-19
- Built pre-contact features, a 70/30 time split, model selection on training rows only, a final test, drift checks, three figures and the model card. Added `python/analysis/eda.py`: column profile, Cramer's V, Wilson intervals and two-proportion z-tests.
- **Result:** the chosen logistic model does not beat the simple rule (past subscribers first, refusals last, cellular first). Top 30% of each month's list: rule 41.2% of subscribers, model 38.0%, random 30.0%. Recommendation: use the rule.
- Executed: `make transform validate analyze model`; 14 of 14 SQL checks passed; 39 tests passed (13 new). A rerun gave identical metric files.
- Decisions: same-month AUC is the main measure, because ordinary AUC rewards knowing good months. Boosting had to win by 0.01 on training folds and did not. It scored slightly higher on the test rows; the choice was not changed afterwards.
- Caution: the rule has hindsight from Day 2. Training rows alone do not prove "past subscribers first" (50 people).
- The F1 threshold selected 99.6% of people and predictions averaged 8.6% against 24.6% actual, so use order, not probabilities.
- Run `make model` again after `make transform` only if the facts change; the scores table has no foreign key, and a test checks that it matches.
- Day 4: `make export` is the last placeholder. Predictive Targeting page can use `docs/model/deciles.csv`, `tradeoff.csv` and `calibration.csv`.

### Day 3 follow-up: did we miss something?
- Added query 10 (calls per subscription) and `python/analysis/campaign_efficiency.py` (calling-day check, daily volume, rule test plan).
- **Reframes Day 2:** response rose from 4.8% to 52.1% while calls fell from 77,513 to 3,921, and 2010 brought fewer subscriptions than 2009. Never report the rate alone.
- **Stricter check:** Day 2 and 3 intervals treated people as independent, but calls cluster by day. Redrawing whole days changes no headline finding. The model-against-rule intervals now use this method; they are wider and the conclusion is the same.
- **Rejected:** weekday. It fails the calling-day check.
- **New, association only:** busier days had lower response within the same month. It holds among people called once, so it is not caused by how records are dated. List quality may explain it.
- The rule added almost nothing in 2008, when few people had a history. Ordering new people remains an open gap.
- Day 4: the Executive Overview should show calls and subscriptions beside the response rate.

### Day 3 follow-up: audience insights
- Added query 11 and `python/analysis/audience_insights.py`, both checked within the same month and by calling day.
- **Age among new people:** under 35 and 60+ beat 35 to 59. Adding this to the rule lifts the top-30% share found from 41.2% to 43.2%. Age groups were chosen after seeing the data, so it needs a new test.
- **Repeat calls:** a second or third call to a past subscriber beat a first call to a new person (odds 3.23), and half of the past subscribers who did not sign up got one call. This refines the Day 2 call cap: the limit should depend on history.
- The published rule, test plan and model comparison still use the original rule without age.
- Explored and left out: days since the last campaign, number of earlier contacts.

## Day 4: 2026-12-19 (built; dashboards and publishing open)
- `make export` writes seven summary files for Tableau. Tests confirm they add up to 41,188 records, 105,754 calls and 4,640 subscriptions. Build guide with check numbers: `tableau/README.md`.
- Wrote `docs/CASE_STUDY.md` and shortened `README.md`; detail moved to the case study.
- **Insight review (one pass):**
  - Changed: "60 and over" mostly reflects retired people; without them there is no clear effect. Under 35 holds within month and channel.
  - Changed: age improved the rule in 2009 but not in 2010, and a test would take about 28 months at 2009 volumes. It is now only a tie-breaker.
  - Confirmed: the rule saves calls, not only people (6.0 calls per subscription against 8.6 in the top 30%).
  - New: allowing past subscribers three calls instead of one can be tested in about 6 months, even at half the gain.
- **Clean clone:** rebuilt from a fresh clone with an empty database, using the saved data file (checksum matched). All targets ran, 14 SQL checks and 58 tests passed, and every committed result file was reproduced exactly.
- **Workbook:** at the owner's request, `make workbook` now builds `tableau/bank_marketing.twbx` (16 charts, 3 pages). Opened in Tableau Public and compared with the guide's check numbers. The owner published it to Tableau Public.
- Added `tableauhyperapi` (owner approved), because Tableau Public accepts only its own extract files. Usage reporting to Tableau is off.
- **Fault found on the live page:** the Year filter changed only one chart, though it worked in the app. Tableau had saved it as one filter across three files, because all three filter a field called `year`. Page 1 now uses its own field name, with a test. History, Channel and the lift filter were correct.
- Owner republished the fix. Every filter was clicked on the live page and the results matched the data.
- **Pages 2 and 3 redesigned (owner decision):** a review found they explained the analysis but did not help a manager decide. Page 2 now shows how large each group is, instead of age. Page 3 now shows what calling 20, 30 or 50% of the list wins and misses, with a "What to do" box, instead of the precision chart.
- **Caution found on the way:** over all years, past subscribers are 3% of contacts and 19% of subscriptions, but that gap is inflated by timing. The page compares groups within one year only.
- **Two wording fixes:** the page 2 title now says most of the list is other people, which holds in every year. Page 3 now gives the 95% interval of the gain at 30% (about 300 to 365).
- **Moving between pages:** Tableau Public's tabs listed all 22 charts, even those hidden in the workbook. Each page now has three buttons instead, and tabs are off.
- Owner republished. The page buttons and every filter were clicked on the live site and matched the data. Screenshots replaced. 68 tests and 14 SQL checks pass.

### Evidence review (owner request)
- Recomputed the headline numbers from the raw file with separate code; all matched. Then re-tested every finding and recommendation. Grades: `docs/EVIDENCE_REVIEW.md`.
- **Withdrawn:** under-35s first (reversed in 2010); "the bank gave up early" (no reason for stopping is recorded); the ten-call limit as a saving (97% of those calls were in 2008).
- **Corrected:** 2010 won about half of 2009's subscriptions, not "fewer than half", once both cover the same months. Over-60s: the advantage appeared only among retired people, which is a pattern, not a cause.
- **Rule against model:** the parts supported by training records alone lose to the model at 20% and 30%. On 2010 alone, with all three parts already supported by 2008-2009 data, the rule finds 44.6%. **Corrected the same day:** the 37.7% first reported for the model was unfair, because it stopped learning in April 2009. Retrained on 2008-2009 it finds 43.5%, nearly level.
- **New limit:** every past subscriber was last contacted within 27 days (median 5), so the advice covers recent subscribers only.
- **Exception to "refusals last":** the 142 who refused within the previous month did better than new people (odds ratio 1.87).
- Removed the withdrawn "Rule with age" from the lift filter on page 3. Every other dashboard number is unchanged.
- README and case study keep their earlier published wording, with only the inaccurate sentences corrected (owner decision).
- Rounding fixed: the rule finds 41.3% at the top 30% (41.254%), not 41.2%, and misses 58.7%.
- 80 tests and 14 SQL checks pass. The owner republished the corrected workbook. Its buttons and filters were checked live and matched the data; screenshots replaced.
- Owner republished without "Rule with age" on 2026-12-19 at 04:04. Page buttons and a sample of filters checked live; numbers match. Screenshots replaced.
- Case study opening now states the rule and the gain of about 340 subscribers (owner approved).
- Full rerun from the raw file reproduced every saved result. It led to the fair 2010 comparison above, and to two checks that support the rule: it beats random order without recent subscribers (35.4% at the top 30%, all 18 months), and recent subscribers respond as well 6 to 27 days after contact as within 5.
- Owner republished with the fair comparison on 2026-12-19 at 04:19. Buttons and filters checked live; numbers match. Screenshots replaced.
- Navigation (owner request): the README has a "Find what you need" table, proof links under every finding and two diagrams; `sql/`, `python/` and `docs/` have guides; loose result files moved to `docs/results/`; the empty `notebooks/` folder was removed. A full rerun gave identical results. 93 tests pass, including one that follows every local link.
- README rebuilt so the story comes first and the evidence second; this log moved into `docs/` (owner decision).
- Open: make the repo public; `v1.0` tag.

## 2026-12-20: The story in charts (owner request)
- README findings are now five short sections, each with a chart that states its point, then what to do, what it's worth and what can't be proven. The Predictive Targeting screenshot replaces Response Drivers.
- **New, who says yes most:** over-65s (47.2%) and students (31.4%) lead, but were only about 12% above everyone called in the same months. Not a reason to call first.
- **New, when to stop:** the last 40% of the list took 12.3 calls per subscription, against 7.0 for the first 60%. The jump is in both 2009 and 2010, but the level changes each year. Found after seeing the data, so graded "pattern only".
- After publishing, GitHub's zoom buttons were found to cover parts of both README diagrams, so both are now text. Section 4 was shortened.
- Looked at and left out: a heat map of how the inputs relate. It does not include who said yes. The economic figures change far more between months than within them, so they say when, not who.
- Code: `python/analysis/story.py`, run by `make analyze`. Tests: `tests/test_story.py`.
- First drawn from the raw file, then again through the database with `make analyze`: every result and chart was identical. 100 tests and 14 SQL checks pass.
