## monthly_billing_previous_month view

Run the following query in BQ to set up a new view that holds the latest billing information for each customer.

```sql
CREATE OR REPLACE VIEW `iconic-post-404415.wdi_bigq_google_billing_dataset.monthly_billing_previous_month` AS

WITH date_bounds AS (
  SELECT
    DATE_TRUNC(DATE_SUB(CURRENT_DATE(), INTERVAL 1 MONTH), MONTH) AS first_day,
    LAST_DAY(DATE_SUB(CURRENT_DATE(), INTERVAL 1 MONTH))           AS last_day
)

SELECT
  (
    SELECT value
    FROM UNNEST(system_labels) AS ws_labels
    WHERE ws_labels.key = 'workspace.googleapis.com/domain_name'
  ) AS domain_name,

  billing_account_id         AS customer_id,
  sku.description            AS sku_name,
  sku.id                     AS sku_id,

  (
    SELECT value
    FROM UNNEST(system_labels) AS ws_labels
    WHERE ws_labels.key = 'workspace.googleapis.com/usage_type'
  ) AS description,

  (
    SELECT value
    FROM UNNEST(system_labels) AS ws_labels
    WHERE ws_labels.key = 'workspace.googleapis.com/order_id'
  ) AS order_name,

  FORMAT_TIMESTAMP('%b %d',
    TIMESTAMP_TRUNC(usage_start_time, DAY),
    'UTC'
  ) AS start_date,

  FORMAT_TIMESTAMP('%b %d',
    TIMESTAMP_SUB(TIMESTAMP_TRUNC(usage_end_time, DAY), INTERVAL 1 MINUTE),
    'UTC'
  ) AS end_date,

  SUM(usage.amount_in_pricing_unit) AS quantity,

  (
    SELECT value
    FROM UNNEST(system_labels) AS ws_labels
    WHERE ws_labels.key = 'workspace.googleapis.com/purchase_order_id'
  ) AS po_number,

  SUM(cost) AS amount,

  CASE
    WHEN SUM(usage.amount_in_pricing_unit) = 0 THEN NULL
    ELSE SUM(cost) / SUM(usage.amount_in_pricing_unit)
  END AS unit_price

FROM
  `iconic-post-404415.wdi_bigq_google_billing_dataset.reseller_billing_detailed_export_v1`,
  date_bounds

WHERE
  DATE(usage_start_time)
    BETWEEN date_bounds.first_day
        AND date_bounds.last_day

GROUP BY
  domain_name,
  customer_id,
  sku_name,
  sku_id,
  description,
  order_name,
  start_date,
  end_date,
  po_number

HAVING
  amount != 0

ORDER BY
  domain_name,
  order_name,
  end_date,
  start_date;
```

Drops the expiration date so the view does not expire:
```sql
ALTER VIEW `iconic-post-404415.wdi_bigq_google_billing_dataset.monthly_billing_previous_month`
SET OPTIONS (expiration_timestamp = NULL);
```
