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
SELECT
    R.RAW_PAYLOAD:member_id::VARCHAR,

    TRY_TO_DATE(
        R.RAW_PAYLOAD:feed_date::VARCHAR,
        'YYYYMMDD'
    ),

    F.VALUE:txn_id::VARCHAR,

    TRY_TO_DATE(
        F.VALUE:txn_date::VARCHAR,
        'YYYYMMDD'
    ),

    F.VALUE:partner::VARCHAR,
    TRY_TO_NUMBER(F.VALUE:miles_redeemed::VARCHAR),
    F.VALUE:status::VARCHAR,

    R.BATCH_ID,
    R.SOURCE_FILE_NAME,
    R.SOURCE_ROW_NUMBER,

    CASE
        WHEN R.RAW_PAYLOAD:member_id IS NOT NULL
         AND F.VALUE:txn_id IS NOT NULL
         AND TRY_TO_DATE(F.VALUE:txn_date::VARCHAR, 'YYYYMMDD') IS NOT NULL
         AND TRY_TO_NUMBER(F.VALUE:miles_redeemed::VARCHAR) IS NOT NULL
        THEN TRUE
        ELSE FALSE
    END,

    CASE
        WHEN R.RAW_PAYLOAD:member_id IS NULL THEN 'Missing member ID'
        WHEN F.VALUE:txn_id IS NULL THEN 'Missing transaction ID'
        WHEN TRY_TO_DATE(F.VALUE:txn_date::VARCHAR, 'YYYYMMDD') IS NULL
            THEN 'Invalid transaction date'
        WHEN TRY_TO_NUMBER(F.VALUE:miles_redeemed::VARCHAR) IS NULL
            THEN 'Invalid miles redeemed'
        ELSE NULL
    END

FROM SKYPOINTS_DB.STAGING.REDEMPTION_RAW R,
LATERAL FLATTEN(
    INPUT => R.RAW_PAYLOAD:redemptions
) F;