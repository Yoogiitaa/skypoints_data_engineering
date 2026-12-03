
SET BATCH_ID = 'SKYPOINTS_20261203143054_8D180BCC';

INSERT INTO SKYPOINTS_DB.STAGING.REDEMPTION_STG (
    MEMBER_ID,
    FEED_DATE,
    TXN_ID,
    TXN_DATE,
    PARTNER,
    MILES_REDEEMED,
    STATUS,
    BATCH_ID,
    SOURCE_FILE_NAME,
    SOURCE_ROW_NUMBER,
    IS_VALID,
    REJECTION_REASON
)
WITH FLATTENED AS (
    SELECT
        R.RAW_PAYLOAD:member_id::VARCHAR AS MEMBER_ID,
        TRY_TO_DATE(
            R.RAW_PAYLOAD:feed_date::VARCHAR,
            'YYYYMMDD'
        ) AS FEED_DATE,
        F.VALUE:txn_id::VARCHAR AS TXN_ID,
        TRY_TO_DATE(
            F.VALUE:txn_date::VARCHAR,
            'YYYYMMDD'
        ) AS TXN_DATE,
        F.VALUE:partner::VARCHAR AS PARTNER,
        TRY_TO_NUMBER(
            F.VALUE:miles_redeemed::VARCHAR
        ) AS MILES_REDEEMED,
        F.VALUE:status::VARCHAR AS STATUS,
        R.BATCH_ID,
        R.SOURCE_FILE_NAME,
        R.SOURCE_ROW_NUMBER
    FROM SKYPOINTS_DB.STAGING.REDEMPTION_RAW R,
    LATERAL FLATTEN(
        INPUT => R.RAW_PAYLOAD:redemptions
    ) F
    WHERE R.BATCH_ID = $BATCH_ID
),
VALIDATED AS (
    SELECT *,
        CASE
            WHEN MEMBER_ID IS NULL OR TRIM(MEMBER_ID) = ''
                THEN 'Missing member ID'
            WHEN FEED_DATE IS NULL
                THEN 'Invalid feed date'
            WHEN TXN_ID IS NULL OR TRIM(TXN_ID) = ''
                THEN 'Missing transaction ID'
            WHEN TXN_DATE IS NULL
                THEN 'Invalid transaction date'
            WHEN PARTNER IS NULL OR TRIM(PARTNER) = ''
                THEN 'Missing partner'
            WHEN MILES_REDEEMED IS NULL
                THEN 'Invalid miles redeemed'
            WHEN MILES_REDEEMED < 0
                THEN 'Negative miles redeemed'
            WHEN STATUS IS NULL OR TRIM(STATUS) = ''
                THEN 'Missing transaction status'
            ELSE NULL
        END AS REJECTION_REASON
    FROM FLATTENED
)
SELECT
    V.MEMBER_ID,
    V.FEED_DATE,
    V.TXN_ID,
    V.TXN_DATE,
    V.PARTNER,
    V.MILES_REDEEMED,
    V.STATUS,
    V.BATCH_ID,
    V.SOURCE_FILE_NAME,
    V.SOURCE_ROW_NUMBER,
    V.REJECTION_REASON IS NULL AS IS_VALID,
    V.REJECTION_REASON
FROM VALIDATED V
WHERE NOT EXISTS (
    SELECT 1
    FROM SKYPOINTS_DB.STAGING.REDEMPTION_STG T
    WHERE T.BATCH_ID = V.BATCH_ID
      AND T.SOURCE_FILE_NAME = V.SOURCE_FILE_NAME
      AND T.SOURCE_ROW_NUMBER = V.SOURCE_ROW_NUMBER
      AND T.TXN_ID = V.TXN_ID
);
