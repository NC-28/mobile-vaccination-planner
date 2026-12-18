// what the api allows one account, and how long a login lasts, as the backend has them
export const MAX_CAMPAIGNS = 20 // MAX_CAMPAIGNS in campaigns/query.py
export const MAX_UNITS = 20 // MAX_UNITS in mobile_units/query.py
export const MAX_OWN_SITES = 100 // MAX_OWN_SITES in vaccination_sites/query.py, for each kind of site
export const LOGIN_DAYS = 7 // LOGIN_SECONDS in security/accounts.py
// the most doses a loaded place gets in a day, FEMA's figure: DEFAULT_CAPACITY in candidate_sites/query.py. FEMA's
// playbook is the source that candidate_sites/README.md names
export const DOSES_PER_SITE = 250
export const FEMA_PLAYBOOK = 'https://www.fema.gov/sites/default/files/documents/fema_community-vaccination-centers_playbook_04-23-2021.pdf'
// how close picking one place at a time comes to the best choice, in percent: ARCHITECTURE.md
export const GREEDY_SHARE = 63
