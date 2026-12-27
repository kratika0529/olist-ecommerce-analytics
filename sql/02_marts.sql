-- Star schema. Scope: DELIVERED orders, Jan 2017 to Aug 2018 (complete months only).
-- Revenue = item price (freight reported separately). The source has no cost data, so no profit.

CREATE OR REPLACE TABLE dim_product AS
SELECT p.product_id,
       COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category
FROM products p LEFT JOIN translation t USING (product_category_name);

-- One review per order: the most recently answered one.
CREATE OR REPLACE TABLE order_review AS
SELECT order_id, review_score FROM reviews
QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY review_answer_timestamp DESC, review_id) = 1;

CREATE OR REPLACE TABLE fact_orders AS
WITH v AS (
  SELECT order_id, SUM(price) AS revenue, SUM(freight_value) AS freight, COUNT(*) AS items
  FROM items GROUP BY 1
)
SELECT o.order_id,
       c.customer_unique_id AS customer_id,        -- the real person (customer_id is per order)
       c.customer_state AS state,
       CAST(o.order_purchase_timestamp AS DATE) AS order_date,
       CAST(date_trunc('month', o.order_purchase_timestamp) AS DATE) AS month,
       v.revenue, v.freight, v.items,
       date_diff('day', o.order_purchase_timestamp, o.order_delivered_customer_date) AS delivery_days,
       CASE WHEN o.order_delivered_customer_date IS NULL THEN NULL
            ELSE CAST(o.order_delivered_customer_date AS DATE) > CAST(o.order_estimated_delivery_date AS DATE)
       END AS is_late,
       r.review_score,
       ROW_NUMBER() OVER (PARTITION BY c.customer_unique_id ORDER BY o.order_purchase_timestamp, o.order_id) AS order_seq
FROM orders o
JOIN customers c USING (customer_id)
JOIN v USING (order_id)
LEFT JOIN order_review r USING (order_id)
WHERE o.order_status = 'delivered'
  AND o.order_purchase_timestamp >= '2017-01-01'
  AND o.order_purchase_timestamp <  '2018-09-01';

CREATE OR REPLACE TABLE fact_items AS
SELECT i.order_id, i.order_item_id, i.product_id, p.category, f.customer_id, f.state,
       f.order_date, f.month, i.price AS revenue, i.freight_value AS freight
FROM items i JOIN fact_orders f USING (order_id) LEFT JOIN dim_product p USING (product_id);
