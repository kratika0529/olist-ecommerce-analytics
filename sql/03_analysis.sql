-- name: monthly_kpis
SELECT month, COUNT(*) AS orders, COUNT(DISTINCT customer_id) AS customers,
       SUM(revenue) AS revenue, SUM(freight) AS freight, SUM(revenue)/COUNT(*) AS aov,
       SUM(revenue)/LAG(SUM(revenue)) OVER (ORDER BY month) - 1 AS revenue_mom,
       AVG(is_late::INT) AS late_rate, AVG(review_score) AS avg_review
FROM fact_orders GROUP BY month ORDER BY month;

-- name: yoy_drivers
-- Like-for-like: Jan-Aug 2017 vs Jan-Aug 2018.
SELECT year(order_date) AS year, COUNT(*) AS orders, SUM(revenue) AS revenue, SUM(revenue)/COUNT(*) AS aov
FROM fact_orders WHERE month(order_date) <= 8 GROUP BY 1 ORDER BY 1;

-- name: category_performance
WITH c AS (
  SELECT category,
         SUM(revenue) AS revenue, COUNT(*) AS items, COUNT(DISTINCT order_id) AS orders,
         SUM(freight)/SUM(revenue) AS freight_ratio,
         SUM(revenue) FILTER (WHERE year(order_date)=2017 AND month(order_date)<=8) AS rev_2017_ytd,
         SUM(revenue) FILTER (WHERE year(order_date)=2018) AS rev_2018_ytd
  FROM fact_items GROUP BY 1),
rv AS (
  SELECT category, AVG(review_score) AS avg_review
  FROM (SELECT DISTINCT i.category, i.order_id, f.review_score FROM fact_items i JOIN fact_orders f USING (order_id))
  GROUP BY 1)
SELECT c.*, rv.avg_review, revenue / SUM(revenue) OVER () AS share,
       SUM(revenue) OVER (ORDER BY revenue DESC, category) / SUM(revenue) OVER () AS cumulative_share
FROM c JOIN rv USING (category) ORDER BY revenue DESC, category;

-- name: state_performance
SELECT state, COUNT(*) AS orders, COUNT(DISTINCT customer_id) AS customers, SUM(revenue) AS revenue,
       SUM(revenue)/COUNT(*) AS aov, SUM(freight)/SUM(revenue) AS freight_ratio,
       AVG(delivery_days) AS delivery_days, AVG(is_late::INT) AS late_rate, AVG(review_score) AS avg_review
FROM fact_orders GROUP BY 1 ORDER BY revenue DESC;

-- name: delivery_vs_review
SELECT CASE WHEN delay <= 0 THEN '1. On time or early' WHEN delay <= 3 THEN '2. 1-3 days late'
            WHEN delay <= 7 THEN '3. 4-7 days late' ELSE '4. 8+ days late' END AS bucket,
       COUNT(*) AS orders, AVG(review_score) AS avg_review, AVG((review_score <= 2)::INT) AS low_review_rate
FROM (SELECT f.review_score,
             date_diff('day', CAST(o.order_estimated_delivery_date AS DATE), CAST(o.order_delivered_customer_date AS DATE)) AS delay
      FROM fact_orders f JOIN orders o USING (order_id)
      WHERE f.review_score IS NOT NULL AND o.order_delivered_customer_date IS NOT NULL)
GROUP BY 1 ORDER BY 1;
