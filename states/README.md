# State code

This directory contains the code and raw data for states.

Raw data:

- `states.csv`: state codes, names and locations. Where they come from wasn't
  recorded
- `census_states.txt`: Census 2020 state file, used for the FIPS codes.
  Downloaded 2026-10-27 from
  https://www2.census.gov/geo/docs/reference/cenpop2020/CenPop2020_Mean_ST.txt
  (renamed, not edited)

To load: `python -m states.load`
