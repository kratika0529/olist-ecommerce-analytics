# Power BI report: build guide (about 60-90 minutes)

This folder holds the data model inputs, measures and theme. You build the `.pbix` in Power BI Desktop (Windows, free).

## 1. Load
Run `python run_all.py`, then **Get data > Text/CSV** for all six files in `powerbi/data/`.
Set `date` columns to Date, money columns to Decimal. Apply **View > Themes > Browse > theme.json**.

## 2. Relationships (all one-to-many, single direction)
| From (one) | To (many) |
|---|---|
| dim_date[date] | fact_orders[order_date], fact_items[order_date] |
| dim_state[state] | fact_orders[state], fact_items[state] |
| dim_customer[customer_id] | fact_orders[customer_id], fact_items[customer_id] |
| dim_product[product_id] | fact_items[product_id] |

Do not relate the two fact tables to each other. Mark `dim_date` as the date table.
Sort `month_name` by `month_no`.

## 3. Add the measures in `measures.dax`

## 4. Check your numbers (no filters)
| Measure | Expected |
|---|---|
| Revenue | 13,181,027 |
| Orders | 96,211 |
| AOV | 137.00 |
| Customers | 93,104 |
| Repeat Rate | 3.00% |
| Late Rate | 6.79% |
| Avg Review | 4.16 |
| Revenue YoY % (year = 2018) | 141.1% |

If one differs, check the relationships and data types first.

## 5. Pages
1. **Overview**: cards (Revenue, Orders, AOV, Late Rate, Avg Review), column chart of Revenue by year_month, line of Orders, slicers for year and state.
2. **Customers**: cards (Customers, Repeat Rate, Inactive Customers), bar of Revenue by segment, table of segment with Customers and AOV.
3. **Products & regions**: top-12 category bar (Top N filter), matrix of state with Revenue, AOV, Late Rate.
4. **Delivery**: add a calculated column, then chart Low Review Rate by it:
   `Delivery Bucket = SWITCH(TRUE(), ISBLANK(fact_orders[is_late]), "Unknown", fact_orders[is_late] = 1, "Late", "On time")`

Category slicers filter `Revenue` (from items), not order-level measures such as `Orders`.

## 6. Publish
**Home > Publish** needs a Power BI work or school account. Without one, save the `.pbix` to the repo and add page screenshots to the README.
