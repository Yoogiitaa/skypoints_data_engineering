-- =====================================================
-- START BATCH AUDIT
-- =====================================================

SET BATCH_ID = 'COUNTRY_CHANGE_TEST_003';

SET SOURCE_FILE = 'member_country_change_test_003.txt';

MERGE INTO SKYPOINTS_DB.DWH.BATCH_LOG T

USING (
    SELECT
        $BATCH_ID AS BATCH_ID,
        $SOURCE_FILE AS SOURCE_FILE_NAME
) S

ON T.BATCH_ID = S.BATCH_ID

WHEN NOT MATCHED THEN
    INSERT (
        BATCH_ID,
        SOURCE_FILE_NAME,
        BATCH_STATUS,
        START_TIME
    )
    VALUES (
        S.BATCH_ID,
        S.SOURCE_FILE_NAME,
        'STARTED',
        CURRENT_TIMESTAMP()
    );