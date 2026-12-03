-- Identify the batch being processed
SET BATCH_ID = 'COUNTRY_CHANGE_TEST_002';

SET SOURCE_FILE = 'member_country_change_test_002.txt';

-- Create the batch audit record if it does not already exist
MERGE INTO SKYPOINTS_DB.DWH.BATCH_LOG AS T
USING (
    SELECT
        $BATCH_ID AS BATCH_ID,
        $SOURCE_FILE AS SOURCE_FILE_NAME
) AS S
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