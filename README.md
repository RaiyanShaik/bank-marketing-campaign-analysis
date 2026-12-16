# Bank Marketing Campaign Analysis

**Status:** SQL pipeline, tests and nine SQL analyses complete. Statistics, predictive models and dashboards are next.

## Business question

How can a bank make direct marketing more efficient by prioritizing customers most likely to subscribe to a term deposit?

## Company and data

| Company (linked to data source) | Data |
|---|---|
| [A Portuguese bank](https://archive.ics.uci.edu/dataset/222/bank+marketing) (name not disclosed) | 41,188 phone campaign contacts, 2008–2010 |

See `DATA_LICENSE.md` for source and terms, and `data/README.md` for download steps.

## SQL findings so far

All figures come from `make analyze`; full output is in [`docs/sql_results.txt`](docs/sql_results.txt).

- **Response:** 4,640 of 41,188 contacts subscribed (11.3%). The rate rose from 4.8% in 2008 to 19.5% in 2009 and 52.1% in 2010, while yearly contacts fell from 27,690 to 2,058.
- **Previous subscribers:** contacts whose previous campaign ended in success responded at 65.1%, against 8.8% for people with no earlier campaign. The gap also appears within 2009 (56.8% against 18.7%) and 2010 (77.0% against 44.8%).
- **Channel:** cellular looks far better overall (14.7% against 5.2%), but much of that gap reflects timing. In the five periods with at least 100 contacts on both channels, cellular led in three and telephone in two.
- **Calling effort:** 2.1% of records had 11 or more contacts. They used 13.3% of all calls and 3.1% of them subscribed.

These are associations in observational data, not proof of cause.

## How it works

`raw` (source text, unchanged) → `staging` (typed, inferred year, quality flags) → `analytics` (facts and marts). Information known only after a call is kept in a separate table, so it cannot leak into a predictive model. Definitions are in [`docs/data_dictionary.md`](docs/data_dictionary.md).

## Run it

Needs Docker and Python 3.12. First download the data (`data/README.md`) and copy `.env.example` to `.env`, then:

```bash
make setup db-up
make load transform validate
make analyze test
```

## Limitations

- One bank, 2008–2010, during unusual economic conditions.
- The source has no dates or customer IDs. Years are inferred from the file order, and repeat contacts with one person cannot be linked.
