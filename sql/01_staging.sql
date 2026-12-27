-- Typed staging views over the raw CSVs. {raw} is replaced by the loader.
CREATE OR REPLACE TABLE orders    AS SELECT * FROM read_csv_auto('{raw}/olist_orders_dataset.csv');
CREATE OR REPLACE TABLE items     AS SELECT * FROM read_csv_auto('{raw}/olist_order_items_dataset.csv');
CREATE OR REPLACE TABLE customers AS SELECT * FROM read_csv_auto('{raw}/olist_customers_dataset.csv', types={'customer_zip_code_prefix':'VARCHAR'});
CREATE OR REPLACE TABLE payments  AS SELECT * FROM read_csv_auto('{raw}/olist_order_payments_dataset.csv');
CREATE OR REPLACE TABLE reviews   AS SELECT * FROM read_csv_auto('{raw}/olist_order_reviews_dataset.csv');
CREATE OR REPLACE TABLE products  AS SELECT * FROM read_csv_auto('{raw}/olist_products_dataset.csv');
CREATE OR REPLACE TABLE translation AS SELECT * FROM read_csv_auto('{raw}/product_category_name_translation.csv');
