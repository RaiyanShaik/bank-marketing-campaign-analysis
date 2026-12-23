.PHONY: setup db-up load validate transform analyze model export workbook story-workbook test all

# Runs SQL files inside the database container, so psql is not needed on the host.
PSQL = docker compose exec -T db sh -c 'psql -X -q -v ON_ERROR_STOP=1 -P pager=off -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'
PYTHON = PYTHONPATH=python .venv/bin/python

setup:
	python3.12 -m venv .venv
	.venv/bin/pip install -r requirements.txt

.env:
	@echo "Missing .env: copy .env.example to .env and set a local password" && exit 1

db-up: .env
	docker compose up -d --wait

load:
	$(PYTHON) python/ingestion/load_raw.py

transform:
	cat sql/transformations/*.sql | $(PSQL)

validate:
	cat sql/validation/*.sql | $(PSQL)

# Runs every SQL analysis, then the statistical tests, and saves the results in docs/results/.
analyze:
	cat sql/analysis/*.sql | $(PSQL) > docs/results/sql_results.txt
	@echo "Saved docs/results/sql_results.txt"
	$(PYTHON) python/analysis/significance.py
	$(PYTHON) python/analysis/eda.py
	$(PYTHON) python/analysis/campaign_efficiency.py
	$(PYTHON) python/analysis/audience_insights.py
	$(PYTHON) python/analysis/story.py

# Chooses, tests and saves the models, writes analytics.model_scores, then draws the figures
# and re-tests the conclusions.
model:
	$(PYTHON) python/modeling/train.py
	$(PYTHON) python/modeling/figures.py
	$(PYTHON) python/analysis/evidence_review.py

test:
	.venv/bin/pytest -q

# Small summary files for the Tableau dashboards.
export:
	$(PYTHON) python/analysis/export_tableau.py

# The Tableau workbook, built from those files.
workbook:
	$(PYTHON) python/analysis/build_workbook.py

# The redesigned dashboard, in its own file.
story-workbook:
	$(PYTHON) python/analysis/build_story_workbook.py

all: setup db-up load transform validate analyze model export workbook test
