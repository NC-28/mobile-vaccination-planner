include common.mk

# Our directories
API_DIR = server
DB_DIR = data
SEC_DIR = security
STATES_DIR = states
EXAMPLES_DIR = examples
GEO_DIR = geo
COUNTIES_DIR = counties
AREAS_DIR = areas
SITES_DIR = vaccination_sites
CANDIDATES_DIR = candidate_sites
MOBILE_UNITS_DIR = mobile_units
ACCESS_DIR = access
ROUTING_DIR = routing
CAMPAIGNS_DIR = campaigns
DEPLOYMENTS_DIR = deployments
REQ_DIR = .

FORCE:

all_tests: FORCE
	cd $(API_DIR); make tests
	cd $(SEC_DIR); make tests
	cd $(STATES_DIR); make tests
	cd $(EXAMPLES_DIR); make tests
	cd $(DB_DIR); make tests
	cd $(GEO_DIR); make tests
	cd $(COUNTIES_DIR); make tests
	cd $(AREAS_DIR); make tests
	cd $(SITES_DIR); make tests
	cd $(CANDIDATES_DIR); make tests
	cd $(MOBILE_UNITS_DIR); make tests
	cd $(ACCESS_DIR); make tests
	cd $(ROUTING_DIR); make tests
	cd $(CAMPAIGNS_DIR); make tests
	cd $(DEPLOYMENTS_DIR); make tests

# Load every collection, each with its geo index, into the local database.
# For the cloud one, set MONGO_URI and run: make load_data CLOUD_MONGO=1
# (on the command line, since common.mk's CLOUD_MONGO overrides the env).
load_data: FORCE
	python3 -m states.load
	python3 -m counties.load
	python3 -m areas.load
	python3 -m vaccination_sites.load
	python3 -m candidate_sites.load

# Check the data of the 50 states and DC, from the files, without a database.
# Some states only: python3 -m data.state_checks CT WV
check_data: FORCE
	python3 -m data.state_checks

# Save one account's mobile units and campaigns in data/bkup/demo.json, or give
# the saved ones to an account: make load_demo OWNER=<username>
# For the cloud database, add CLOUD_MONGO=1, as above.
save_demo load_demo: FORCE
	python3 -m deployments.demo $(@:_demo=) -- $(OWNER)

dev_env: FORCE
	pip install -r $(REQ_DIR)/requirements-dev.txt
	@echo "You should set PYTHONPATH to: "
	@echo $(shell pwd)
