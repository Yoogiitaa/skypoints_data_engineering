
USE DATABASE SKYPOINTS_DB;

-- Batch identifier for this demonstration
SET BATCH_ID = 'SKYPOINTS_DEMO_001';

-- 1. Load member flat-file records
-- Preserve each complete line as one raw record.

COPY INTO STAGING.MEMBER_RAW
(
    RAW_RECORD,
    RECORD_TYPE,
    SOURCE_FILE_NAME,
    SOURCE_ROW_NUMBER,
    BATCH_ID,
    FILE_DATE
)
FROM (
    SELECT
        $1::VARCHAR,
        SPLIT_PART($1::VARCHAR, '|', 2),
        METADATA$FILENAME,
        METADATA$FILE_ROW_NUMBER,
        $BATCH_ID,
        NULL::DATE
    FROM @STAGING.SKYPOINTS_INBOUND_STAGE
)
FILES = ('members.txt')
FILE_FORMAT = (
    FORMAT_NAME = STAGING.MEMBER_PIPE_FF
)
ON_ERROR = 'ABORT_STATEMENT';


-- 2. Load redemption JSON
-- Preserve the complete JSON document in VARIANT.

COPY INTO STAGING.REDEMPTION_RAW
(
    RAW_PAYLOAD,
    SOURCE_FILE_NAME,
    SOURCE_ROW_NUMBER,
    BATCH_ID,
    FILE_DATE
)
FROM (
    SELECT
        $1,
        METADATA$FILENAME,
        METADATA$FILE_ROW_NUMBER,
        $BATCH_ID,
        NULL::DATE
    FROM @STAGING.SKYPOINTS_INBOUND_STAGE
)
FILES = ('redemptions.json')
FILE_FORMAT = (
    FORMAT_NAME = STAGING.REDEMPTION_JSON_FF
)
ON_ERROR = 'ABORT_STATEMENT';

