
USE DATABASE SKYPOINTS_DB;

CREATE TABLE IF NOT EXISTS STAGING.MEMBER_STG (

    -- Business attributes
    MEMBER_NAME       VARCHAR(255),
    MEMBER_ID         VARCHAR(18),
    ENROLLMENT_DATE   DATE,
    LAST_FLIGHT_DATE  DATE,
    TIER_CODE         CHAR(5),
    AGENT_NAME        VARCHAR(255),
    STATE             CHAR(5),
    COUNTRY           CHAR(5),

    -- Preserve source DOB before conversion
    DOB_RAW           VARCHAR(8),
    DOB               DATE,

    IS_ACTIVE         CHAR(1),

    -- Derived attributes
    AGE               INTEGER,
    STALE_MEMBER      BOOLEAN,

    -- Data quality
    IS_VALID          BOOLEAN,
    REJECTION_REASON  VARCHAR(1000),

    -- Audit metadata
    BATCH_ID          VARCHAR(100),
    SOURCE_FILE_NAME  VARCHAR(500),
    SOURCE_ROW_NUMBER NUMBER,
    LOAD_TIMESTAMP    TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);
