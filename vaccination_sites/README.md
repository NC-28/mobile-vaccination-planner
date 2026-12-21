# Vaccination site code

This directory contains the code and data for vaccination sites. Open
pharmacies that serve the public are used as the existing vaccination sites.

Built data:

- `built_data/pharmacies.csv`: the open pharmacies of the 50 states and DC,
  one row each, with its provider ID, name, address, county and position.
  `python -m vaccination_sites.build --cache <folder>` made it on 2026-12-21,
  from two sources read on 2026-12-19:
  - Which pharmacies are open: the retail pharmacies in the networks of
    Medicare's drug plans, from CMS's "Monthly Prescription Drug Plan
    Formulary and Pharmacy Network Information", the file
    `2027_20261118.zip`, with the networks as of 2026-11-18.
    https://data.cms.gov/provider-summary-by-type-of-service/medicare-part-d-prescribers/monthly-prescription-drug-plan-formulary-and-pharmacy-network-information
  - Names, addresses and kinds: the federal provider registry (NPPES), the
    file `NPPES_Data_Dissemination_December_2026_V2.zip`, with the registry
    as of 2026-12-14. https://download.cms.gov/nppes/NPI_Files.html
- Positions come from the Census Geocoder, else Medicare's supplier list
  (dataset ct36-nrcq), else OpenStreetMap's search. Where the Census and the
  supplier list are over 1 km apart, the one with a pharmacy mapped on
  OpenStreetMap next to it wins. [`data/corrections.csv`](../data/corrections.csv)
  corrects 180 positions by hand and leaves out 1 pharmacy, each with the page
  it comes from. The column `located_by` says which: `census`,
  `supplier_list`, `openstreetmap`, also for a correction from OpenStreetMap's
  page, or `by_hand`. A pharmacy that none of them could place has no
  position, and isn't loaded.
- The two sources are 2.3 and 1.1 GB, and the registry lists people too, so
  the file keeps only the pharmacies and the columns used, as
  [decided](../plans/usa_data/README.md#decisions). How it's built:
  [pharmacies.md](../plans/usa_data/pharmacies.md) and
  [coordinates.md](../plans/usa_data/coordinates.md).

To build: the command above, again while it says that it stopped, since it
stops after 9 minutes. To load: `python -m vaccination_sites.load`
