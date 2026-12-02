# skypoints_data_engineering


## Important Design Decisions

### Business Key
MEMBER_ID is used as the business key instead of MEMBER_NAME.

### Latest Record Wins
The latest member record is determined using SOURCE_UPDATED_AT.
SOURCE_VERSION is used as a secondary ordering field.

### Source Dependency
The original assessment does not provide a source update
timestamp or version. These fields are proposed additions
that should be supplied by the source system.

### Country Movement
When a member changes countries, the previous country
assignment must be removed from the current membership
tables and the latest country assignment must be applied.
