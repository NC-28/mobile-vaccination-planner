# Area code

This directory contains the code and raw data for areas. Each area is a 2020
census tract.

Raw data: one file for each of the 50 states and DC, 51 in all, named
`census_tracts_<code>.txt` with the state's code in small letters, such as
`census_tracts_ny.txt`. Each is the Census 2020 Centers of Population tract file
of its state, from
https://www2.census.gov/geo/docs/reference/cenpop2020/tract/CenPop2020_Mean_TR<state FIPS>.txt,
renamed and not edited. New York's was downloaded on 2026-11-03, the other 50
on 2026-12-19. Puerto Rico's isn't here yet.

`states_on.txt` lists the states that are on, one code on each line. Only their
areas are loaded, and the app offers only counties that have areas. Taking a
state off the list deletes its areas at the next load. A code without a file is
refused.

To load: `python -m areas.load`
