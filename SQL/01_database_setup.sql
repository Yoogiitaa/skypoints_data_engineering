
/*
Project: SkyPoints Data Engineering
Assessment: Incubyte Data Engineer

Purpose:
Initialize the Snowflake database and schemas.

Architecture:
STAGING           - Raw and staging data
INTEGRATION_SCHEMA - Curated business data
DWH               - Audit and monitoring
GIT_SCHEMA        - Git repository integration

Business Key:
MEMBER_ID
*/

-- 1. Create database if it does not exist
CREATE DATABASE IF NOT EXISTS SKYPOINTS_DB;

-- 2. Set database context
USE DATABASE SKYPOINTS_DB;

-- 3. Create project schemas
CREATE SCHEMA IF NOT EXISTS STAGING;

CREATE SCHEMA IF NOT EXISTS INTEGRATION_SCHEMA;

CREATE SCHEMA IF NOT EXISTS DWH;

CREATE SCHEMA IF NOT EXISTS GIT_SCHEMA;

-- 4. Set default working schema
USE SCHEMA STAGING;

-- 5. Set compute warehouse
USE WAREHOUSE SNOWFLAKE_LEARNING_WH;

-- 6. Verify database and schema
SELECT
    CURRENT_DATABASE() AS DATABASE_NAME,
    CURRENT_SCHEMA() AS SCHEMA_NAME,
    CURRENT_WAREHOUSE() AS WAREHOUSE_NAME;
