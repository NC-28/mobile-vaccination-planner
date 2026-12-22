"""
A campaign from start to finish, through the API, in this run's own database: two mobile units, a campaign, optimize,
a scenario with 500 doses and the route. Then it deletes all of that again. The account is stored as the API's tests
do it, without a password, so nothing asks Cloudflare. It stops in any other database, and if the account is there
already and isn't one it made. Start it with py.sh: pilot.py 09003
"""
import os
import sys
import time

import campaigns.query as campaigns_qry
import counties.query as counties_qry
import data.db_connect as dbc
import mobile_units.query as units_qry
import security.accounts as accounts
import server.shared as shared
from security.security import OWNER
from server.endpoints import app

USERNAME = 'planner'
MARK = f'not a hash of {USERNAME}'  # how the pilot knows its own account
HOURS = {'days': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri'], 'start': '09:00', 'end': '17:00'}

client = app.test_client()
headers = {}


def step(what, method, path, body=None):
    """Send one request, print how it went, and stop at an error."""
    start = time.perf_counter()
    answer = getattr(client, method)(path, json=body, headers=headers)
    print(f'{what}: {answer.status_code} after {time.perf_counter() - start:.2f} s')
    if answer.status_code >= 400:
        print(answer.get_json(silent=True))
        sys.exit(1)
    return answer.get_json(silent=True)


def main():
    address = dbc.connect_db().address
    if address[1] != int(os.environ['DB_PORT']):
        sys.exit(f'not the database of this run: {address}')
    fips = sys.argv[1]
    county = dbc.read_one(counties_qry.COUNTIES_COLLECTION, {dbc.MONGO_ID: fips})
    account = {dbc.MONGO_ID: USERNAME, accounts.PASSWORD_HASH: MARK}
    found = dbc.read_one(accounts.ACCOUNTS_COLLECTION, {dbc.MONGO_ID: USERNAME})
    if found and found[accounts.PASSWORD_HASH] != MARK:
        sys.exit(f'{USERNAME} has an account here that the pilot did not make: it stops')
    if not found:
        dbc.create(accounts.ACCOUNTS_COLLECTION, dict(account))
    headers[shared.AUTHORIZATION] = f'{shared.BEARER} {accounts.make_login(account)}'
    # what a try that broke off left behind. Only the pilot uses this account here
    for leftover in campaigns_qry.get_campaigns(USERNAME):
        campaigns_qry.delete_campaign(leftover[campaigns_qry.ID])
    dbc.delete_many(units_qry.UNITS_COLLECTION, {OWNER: USERNAME})
    print(f'{county[counties_qry.NAME]} ({fips}), as {USERNAME}')
    units = [step(f'add van {n}', 'post', '/mobile-units', {
        'name': f'Pilot van {n}', 'dose_capacity': 500, 'active': True,
        'operating_window': HOURS, 'base_location': county[dbc.LOCATION]})['id'] for n in (1, 2)]
    campaign = step('add the campaign', 'post', '/campaigns', {
        'name': f'Pilot in {county[counties_qry.NAME]}', 'county_fips': fips,
        'available_doses': 1000, 'unit_ids': units, 'first_day': '2027-01-11',
        'last_day': '2027-01-12', 'radius_km': 5, 'objective': 'max_coverage'})['id']
    results = step('optimize', 'post', f'/campaigns/{campaign}/optimize')
    print('   ', results['metrics'])
    scenario = step('a scenario with 500 doses', 'post', f'/campaigns/{campaign}/simulate', {'available_doses': 500})
    print('   ', scenario['metrics'])
    route = step('the route', 'get', f"/deployments/{results['id']}/route")
    print('    visits:', [len(unit['visits']) for unit in route['routes']], 'without a unit:', len(route['unassigned']))
    # by_road is new with routes by road, so a route of before has none
    print('    km, by road:', [(unit['distance_km'], unit.get('by_road')) for unit in route['routes']])
    step('delete the campaign', 'delete', f'/campaigns/{campaign}')
    for unit in units:
        step('delete a van', 'delete', f'/mobile-units/{unit}')
    dbc.delete(accounts.ACCOUNTS_COLLECTION, {dbc.MONGO_ID: USERNAME})
    print('deleted again: the campaign, its results, the vans and the account')


if __name__ == '__main__':
    main()
