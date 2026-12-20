---
sources: campaigns/, mobile_units/, examples/
checked: be6c53f
---

# Campaigns, mobile units and the form helpers

`campaigns/` stores campaigns, checks them and keeps their lifecycle. `mobile_units/` stores the vehicles a campaign sends out. `examples/` has the keys and values the campaign form's description is written in. They leave the HTTP layer to [server](server.md), the optimizer run to [deployments](deployments.md), and who may see an item to [security](security.md). The lifecycle's rules are in [Campaign lifecycle](../../ARCHITECTURE.md#campaign-lifecycle), and what a person sees in [Mobile units](../../README.md#mobile-units) and [Campaigns](../../README.md#campaigns).

## Files

- `campaigns/query.py`: collection `campaigns`. `get_campaigns()`, `get_campaign()`, `add_campaign()`, `update_campaign()`, `apply_action()`, `save_results()`, `delete_campaign()`, `check_settings()`. Private: `_save()`, `_check()`, `_check_limits()`, `_units_to_send()`. Also the field names, `SETTINGS`, `FIELDS`, `OBJECTIVES`, `MAX_CAMPAIGNS`, `MAX_DAYS_APART`, and the texts of the refusals.
- `campaigns/lifecycle.py`: `STATE_TABLE` (state, then action, then the next state), `next_status()`, `status_after_edit()`, and `ConflictError`.
- `campaigns/form.py`: `get_form()`, the description of the new-campaign form.
- `mobile_units/query.py`: collection `mobile_units`. `get_units()`, `get_unit()`, `add_unit()`, `update_unit()`, `delete_unit()`, `_check()`, `MAX_UNITS`.
- `examples/form_filler.py`: the keys and values of a form description (`FLD_NM`, `QSTN`, `CHOICES`, `MULTI`, `INPUT_TYPE`, `NUMERIC`, `DATE`, `TYPECAST`, `INT`, `LOW_VAL`, `DEFAULT`). It also has a command-line filler (`form()`, `get_form_descr()`, `get_input()` and others) that only its own test calls.

## How it connects

- `server/campaign_endpoints.py` calls `campaigns/query.py` and `campaigns/form.py`, and `server/mobile_unit_endpoints.py` calls `mobile_units/query.py`. A campaign's `version` is made there (`version_of()`, `check_version()`). `as_shown()` lists the `actions` a campaign allows from `STATE_TABLE`, so the frontend needn't know them. It still copies which states can't be edited (`NOT_EDITABLE`) and the question for each action in `frontend/src/pages/CampaignsPage.jsx`, and the order of the states (`STEPS`) in `frontend/src/components/StatusScale.jsx`.
- `deployments/optimize.py`: `optimize_campaign()` calls `next_status()` first. Its `_run()`, which scenarios use too, calls `check_settings()`. Then `optimize_campaign()` calls `save_results()`. `deployments/demo.py` and `deployments/route.py` also use these queries, and `routing/unit_assignment.py` reads unit fields by the names in `mobile_units/query.py`.
- `campaigns/query.py` reads `areas` (a county must have areas) and `mobile_units` (through `get_units()`), and deletes results through `deployments/query.py`. It checks values with `check_radius()` and `check_count()` from `access/validation.py`, and `check_fields()` and `check_date()` from `data/checks.py`.
- `mobile_units/query.py` reads `counties` and `areas`: a base must be within `MAX_KM_FROM_COUNTY` of some county's center or of the nearest area, which `read_nearest()` finds with the index on `location`. The center stays in the rule, since only the areas of the states that are on are loaded. The east of Kern County, California, is farther than that from every center.
- Both store with `add()` and read with `owned_by()` from `security/owners.py`.
- `campaigns/form.py` reads `areas` and `counties` for the county choices, `DEFAULT_CAPACITY` from `candidate_sites/query.py` and `DEFAULT_RADIUS_KM` from `access/validation.py`. The frontend's tests use a saved copy of the form, `frontend/src/testdata/form.json`.
- The mobile unit form isn't described by the API. Its fields are in `frontend/src/pages/UnitsPage.jsx`.

## Rules it keeps

- A status changes only through `STATE_TABLE`. A refused change is a `ConflictError`, not a `ValueError`, so the API can tell 409 from 400.
- A new campaign is a Draft with `deployment_id` None. Only `objective` may be left out: `add_campaign()` fills `max_coverage`, the only value in `OBJECTIVES`. The optimizer never reads `objective`.
- `update_campaign()` makes a Draft only if a `SETTINGS` field changed. It calls `status_after_edit()` before anything else, which allows an edit only of a Draft or of a status that has `reopen` in `STATE_TABLE`. So giving Deployed a `reopen` would make it editable. A Deployed or Archived campaign refuses every edit, a rename or an empty body too, with a `ConflictError` that the API answers with 409 and "Can't edit a campaign that is Deployed". `test_a_campaign_that_cannot_be_edited` in `server/tests/test_campaigns.py` and `test_a_locked_campaign_cannot_be_edited` in `campaigns/tests/test_query.py` check it. Such a campaign can still be deleted, and a Deployed one archived.
- Every edit and action goes through `_save()`. The whole campaign as it was read is the filter of the update, so a change made meanwhile matches nothing and raises `ConflictError(CHANGED)`. It checks `matched_count`, not `modified_count`, since optimizing again saves the status it already has. A Draft gets `deployment_id` None, and results the campaign no longer names are deleted.
- `apply_action()` refuses `optimize` with `ValueError(NO_RESULTS)`: only `save_results()` makes a campaign Optimized.
- `delete_campaign()` works in any status, has no "as it was read" check, and deletes the deployments even if the campaign was already gone, since an earlier try may have stopped halfway. Only `?version=`, when it's sent, guards a delete.
- A date is checked by `check_date()`, and the last day is 0 to `MAX_DAYS_APART` days after the first. No date is compared with today.
- A campaign sends out only its owner's units: each listed once, at least one, all active. `_units_to_send()` gives the same error for a unit that doesn't exist and one that is someone else's. Units are checked when `unit_ids` changes and before each optimizer run (`check_settings()`), not on a rename.
- `check_fields()` refuses any field not in `FIELDS`, so `status`, `deployment_id`, `owner` and the old inputs `mobile_units` and `max_sites` can't be set from outside.
- An account has at most `MAX_CAMPAIGNS` campaigns and `MAX_UNITS` units, which `add()` enforces.
- The form has only the simple limits, and leaves out the objective and the units. It asks for at least 1 dose, but the API accepts 0 and plans nothing. Its `doses_per_site`, from `DEFAULT_CAPACITY`, is for the form's hint.

## Tests

- `campaigns/tests/test_query.py`, `campaigns/tests/test_form.py` and `mobile_units/tests/` run on the test database. `campaigns/tests/test_lifecycle.py` and `examples/tests/` need none. Expected values come from `read_areas()` and `read_counties()` (the raw files), the diagram in `ARCHITECTURE.md`, and named constants. The tests read the database directly, not through the functions under test.
- `mobile_units/tests/test_query.py` loads California's areas into the test database for a base near Ridgecrest, which only an area lets in, and one at sea.
- `campaigns/tests/test_lifecycle.py` reads the `stateDiagram-v2` block in `ARCHITECTURE.md` and compares it with `STATE_TABLE`.
- `campaigns/tests/test_query.py`: one case per bad field, the status after each kind of edit, conflicts, results deleted when no longer named, deleting, limits, owners. A test fails when a setting is added to `SETTINGS` without a test of its own.
- `campaigns/tests/test_form.py` fills a campaign using only the description, and `add_campaign()` must accept it. `test_the_form_has_every_field` fails until a new field is in the form.
- `campaigns/tests/conftest.py` has the fixtures `store_unit`, `no_campaigns` and `loaded_areas`. `examples/tests/test_form_filler.py` patches `get_input()`.
- Endpoint tests: `server/tests/test_campaigns.py`, `server/tests/test_mobile_units.py`, and `server/tests/test_deployments.py` for optimize. `test_every_action_there_is` ties `ALL_ACTIONS` and `PUBLIC_ACTIONS` to `STATE_TABLE`.

## Traps

- `update_campaign()` takes the campaign as it was read, with its `id`, status and results, not only the changes.
- `update_unit()` takes the stored `owner` out before it checks, since `_check()` refuses unknown fields. Never add `owner` to `FIELDS`.
- `update_campaign()` checks `unit_ids` against the campaign's owner.
- Deleting or deactivating a unit doesn't touch the campaigns that name it. It shows at their next optimize.
- Mobile units don't need the sites' rule of checking again with both changes: none of their checks compares two fields.
- `examples/form_filler.py` assigns `LOW_VAL` and `HI_VAL` twice. The second values, `low_value` and `high_value`, win, and `frontend/src/components/FieldsForm.jsx` reads `low_value`.
- `frontend/src/limits.test.js` reads the line that sets `MAX_CAMPAIGNS` and `MAX_UNITS` with a pattern, so keep each a plain assignment of a number.

## To change it

- A new campaign field: its name, `SETTINGS` or `FIELDS`, a check in `_check()` or `_check_limits()`, `get_form()` (then save `frontend/src/testdata/form.json` again), `new_campaign_model` in `server/campaign_endpoints.py`, README "Campaigns", and `campaigns/tests/test_query.py`. `settings_model` in `server/deployment_endpoints.py` copies `SETTINGS` by itself. If scenarios may change it: `CAN_CHANGE` in `deployments/optimize.py` and in `frontend/src/pages/ResultsPage.jsx`, `changes_model` in `server/deployment_endpoints.py`, and `SIM_KEYS` in `access/optimizer.py` if the optimizer reads it.
- A new state or action: `STATE_TABLE` and the diagram in `ARCHITECTURE.md` together, `PUBLIC_ACTIONS` in `server/campaign_endpoints.py`, `NOT_EDITABLE` and the questions in `frontend/src/pages/CampaignsPage.jsx`, and `STEPS` in `frontend/src/components/StatusScale.jsx`.
- A new objective: `OBJECTIVES`, code in `access/optimizer.py`, which only maximizes coverage, and a field in the form.
- A new unit field:
  - `mobile_units/query.py`: its constant, `FIELDS`, and its check in `_check()`. A field in `FIELDS` is required, since `check_fields()` refuses a unit without it, so every edit of a stored unit that lacks it fails. For a field that may be missing, pass it as `optional` to `check_fields()` instead, and check it yourself: `TEXT_FIELDS` reads every field it names.
  - Units already stored, and those in `data/bkup/demo.json` and its copy in `frontend/src/example/plan.json`, need it too, or must work without it.
  - `new_unit_model` in `server/mobile_unit_endpoints.py`. `unit_model` and the edit model follow from it, and the route's answer in `server/deployment_endpoints.py` nests `unit_model`.
  - `FIELDS` and `COLUMNS` in `frontend/src/pages/UnitsPage.jsx`, `unitLabel()` in `frontend/src/units.js` if the campaign form should show it, and `routing/unit_assignment.py` if routing uses it.
  - Tests: `mobile_units/tests/test_query.py` (`test_every_field_is_needed` runs over `FIELDS`), `test_swagger_describes_a_unit` in `server/tests/test_mobile_units.py`, which wants the model's fields to equal `FIELDS`, so an optional field changes it too, the units in `server/tests/test_owners.py`, `server/tests/test_permissions.py` and `server/tests/test_deployments.py`, and `frontend/src/pages/UnitsPage.test.jsx`.
  - Saved answers that hold units: `frontend/src/testdata/units.json`, the saved routes in `frontend/src/testdata/` and `frontend/src/example/route.json`.
  - Docs: README "Mobile units", with its example, and the `mobile_units` row under [Data model](../../ARCHITECTURE.md#data-model).
- A new limit: the constant and its test, `frontend/src/limits.js`, and the numbers that `README.md` and `ARCHITECTURE.md` state.
