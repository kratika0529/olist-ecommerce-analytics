# Olist E-commerce Intelligence

Why is revenue changing, who are the valuable customers, and what should the business do next?
An end-to-end analysis of the public Olist marketplace data: SQL model, Python analysis, Excel report,
Power BI model and an interactive web dashboard.

**Live dashboard:** add your GitHub Pages link here

## Headline results
- Revenue up 141% (Jan-Aug 2018 vs 2017), driven by order volume; flat month to month during 2018.
- Only 3.0% of customers ordered more than once.
- 62.4% of late orders got 1-2 stars, against 9.2% of on-time orders.

Details and actions: [reports/insights.md](reports/insights.md)

## How it works
```
raw CSVs -> DuckDB SQL (staging, star schema) -> pandas/NumPy (RFM, cohorts, tests)
         -> docs/index.html (dashboard) | reports/*.xlsx | powerbi/data/*.csv
```

## Run it
```bash
pip install -r requirements.txt
python run_all.py      # downloads the data and rebuilds every output
pytest -q              # reconciles the model against the raw files
```

## Decisions worth reading
- **Customer identity:** `customer_id` is new on every order, so retention uses `customer_unique_id`.
- **RFM frequency:** about 97% bought once, so frequency is 1 / 2 / 3+ instead of quintiles.
- **Complete months only:** late 2016 and Sep-Oct 2018 are sparse and excluded.
- **No profit:** there is no cost data. The Excel margin sheet is a labelled what-if, not a result.
- **Censoring:** cohort cells that cannot be observed yet are blank, not zero.

## Structure
`sql/` model and queries, `src/` pipeline and builders, `tests/`, `docs/` web dashboard,
`reports/` findings and workbook, `powerbi/` measures, theme and build guide.

## Data
[olist/work-at-olist-data](https://github.com/olist/work-at-olist-data). The same data is on
[Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) under CC BY-NC-SA 4.0, so treat this as non-commercial.
