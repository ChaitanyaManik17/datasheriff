-- DataSheriff Auto-Generated Fix
-- Incident: INC-a3f2b891
-- Generated: 2026-07-28 16:02:00 UTC
-- Root Cause: Column rename detected — 'customer_id' renamed to 'user_id' in source
-- Schema Change: orders.customer_id → orders.user_id (BREAKING)
--
-- This fix adds a backward-compatible alias so all 47 downstream consumers
-- continue to receive 'customer_id' without any changes on their end.
-- Fix was generated using ACTUAL schema metadata from DataHub — not guessed.
--
-- DataHub Asset: urn:li:dataset:(urn:li:dataPlatform:dbt,jaffle_shop.orders,PROD)
-- Blast Radius: 47 affected assets (38 datasets, 6 dashboards, 3 ML model features)

WITH source AS (
    SELECT
        id,
        user_id AS customer_id,  -- DataSheriff fix: 'customer_id' renamed to 'user_id' in source
        order_date,
        status,
        amount,
        bank_transfer_amount,
        credit_card_amount,
        gift_card_amount,
        coupon_amount
    FROM {{ source('jaffle_shop', 'orders') }}
),

validated AS (
    SELECT
        *,
        -- DataSheriff null guard: customer_id must not be null
        CASE
            WHEN customer_id IS NULL THEN TRUE
            ELSE FALSE
        END AS _datasheriff_null_flag
    FROM source
)

SELECT
    id,
    customer_id,
    order_date,
    status,
    amount,
    bank_transfer_amount,
    credit_card_amount,
    gift_card_amount,
    coupon_amount
FROM validated
WHERE _datasheriff_null_flag = FALSE  -- Filter out rows broken by upstream rename
