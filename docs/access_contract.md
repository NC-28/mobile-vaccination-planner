# Access + Optimization data contract

All locations are GeoJSON points: {"type": "Point", "coordinates": [lon, lat]}

area:      {id, population, location}
provider:  {id, active, location}
candidate: {id, capacity, location}, and any other fields
campaign:  {id, radius_km, max_sites, available_doses, mobile_units,
            unavailable_site_ids?}

optimize(...) returns:
{
  campaign_id,
  selected_sites: [{site_id, new_area_ids, gain, doses}],
  metrics: {baseline_coverage_pct, post_coverage_pct, additional_population,
            doses_allocated, doses_unused, sites_selected}
}

Notes: Mongo's _id is converted to a string "id" before calling these
functions. The mobile units share the picked sites, so max_sites limits how
many are picked and mobile_units doesn't; but with no units, none are. A
candidate with a capacity of 0 is never picked.

A stored campaign has unit_ids, first_day and last_day instead of max_sites and
mobile_units. deployments/optimize.py works those out: max_sites is the working
days of its units between the two dates, added up, since each visits one site a
day. available_doses is at most what those units carry together.

The providers and candidates are the loaded sites and the ones that the
campaign's owner added.

A saved deployment has what optimize returned, with the name, address and
location of each selected site, plus {id, settings, is_scenario}. Its settings
are the campaign's, with a scenario's changes and unavailable_site_ids. Its
doses_unused counts from the campaign's doses, not from what the units carry.

simulate(campaign, areas, providers, candidates, changes) returns the same
shape as optimize(...). `changes` can hold available_doses, mobile_units,
max_sites, radius_km and unavailable_site_ids. Any other key is ignored. If
radius_km changes, read the providers for the new radius first: the ones read
for a smaller radius can leave out some that are now in range.

Errors: optimize raises OptimizationError (a ValueError, so the API should
answer 400) when radius_km is not a number above 0 and up to 20037 (halfway
round the Earth), or max_sites, available_doses or mobile_units is not a whole
number >= 0.