"""
What the app works out from this run's database. For each county: its areas, the
pharmacies that count for it, its candidate sites, and a plan like the sample
campaign's: 3 mobile units, 1,500 doses, at most 6 sites, 5 km. Start it with py.sh:

    county_numbers.py 36007 06037                          some counties
    county_numbers.py --state NY                           every county of a state
    county_numbers.py --counts                             what each collection holds
    county_numbers.py 06037 --radius 1 --sites 100 --doses 100000   a bigger plan
"""
import argparse
import contextlib
import io
import json
import time

import areas.query as areas_qry
import candidate_sites.query as candidates_qry
import counties.query as counties_qry
import data.db_connect as dbc
import states.query as states_qry
import vaccination_sites.query as sites_qry
from access.optimizer import optimize

COLLECTIONS = (states_qry.STATES_COLLECTION, counties_qry.COUNTIES_COLLECTION,
               areas_qry.AREAS_COLLECTION, sites_qry.SITES_COLLECTION,
               candidates_qry.CANDIDATES_COLLECTION)
UNITS = 3


def county(fips, radius, sites, doses):
    found = dbc.read_one(counties_qry.COUNTIES_COLLECTION, {dbc.MONGO_ID: fips})
    name = found[counties_qry.NAME] if found else None
    areas = areas_qry.get_access_areas(fips)
    if not areas:
        return {'county': fips, 'name': name, 'areas': 0}
    shops = sites_qry.get_access_providers(fips, radius)
    places = candidates_qry.get_access_candidates(fips)
    start = time.perf_counter()
    metrics = optimize({'id': fips, 'radius_km': radius, 'available_doses': doses,
                        'max_sites': sites, 'mobile_units': UNITS},
                       areas, shops, places)['metrics']
    return {'county': fips, 'name': name, 'areas': len(areas),
            'pharmacies in reach': len(shops), 'candidate sites': len(places),
            'before': metrics['baseline_coverage_pct'],
            'after': metrics['post_coverage_pct'],
            'more people': metrics['additional_population'],
            'sites': metrics['sites_selected'],
            'seconds': round(time.perf_counter() - start, 2)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('counties', nargs='*')
    parser.add_argument('--state')
    parser.add_argument('--counts', action='store_true')
    parser.add_argument('--radius', type=float, default=5)
    parser.add_argument('--sites', type=int, default=6)
    parser.add_argument('--doses', type=int, default=1500)
    args = parser.parse_args()
    # db_connect prints where it connects, and only these lines of JSON should come out
    with contextlib.redirect_stdout(io.StringIO()):
        dbc.connect_db()
    if args.counts:
        print(json.dumps({name: dbc.count(name, {}) for name in COLLECTIONS}))
    fips = list(args.counties)
    if args.state:
        state = states_qry.get_states()[args.state]
        fips += sorted(c[counties_qry.FIPS] for c in
                       counties_qry.get_counties(state[states_qry.FIPS]))
    for code in fips:
        print(json.dumps(county(code, args.radius, args.sites, args.doses)))


if __name__ == '__main__':
    main()
