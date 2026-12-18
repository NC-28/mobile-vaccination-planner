# Phase 8: Every state checked

Every state goes through the same checks, and the result is written down. Only New York stays on, as decided: the
others wait for a frontend that can pick a state.

**Read first:** [checks.md](../../checks.md), and "Order of the states" in [states.md](../../states.md).

## Tasks

- **T8.1 The checks of every state.** S3 without codes, for all 51.
- **T8.2 A plan in every state.** With every state on in the run's database, for this task only: the biggest and the
  smallest county of each state, with `county_numbers.py`. 102 plans. The biggest has the most areas. The smallest
  has the fewest, and of two with as many, the one with fewer people.
- **T8.3 Fix what the rules allow.** In a state that fails, up to 10 corrections by hand, where the cause is a pharmacy
  without a position or in the wrong one, as in T3.6. Then the checks again. A state that still fails stays failed,
  with its reason.
- **T8.4 The results.** In [states.md](../../states.md), a section "Checked on <date>" with one row per state: which
  checks passed, which failed and why, and whether it's ready to be turned on. Update the groups in "Order of the
  states" with what was found.
- **T8.5 Back.** Only `NY` in `states_on.txt`, then `load.sh`.

## Checks

| ID | What | How, and when it passes |
| --- | --- | --- |
| C8.1 | A result for every state (once) | All 51 have a row in states.md, and every failed check has a reason |
| C8.2 | The whole country (once) | The checks of "For the whole country" in checks.md: pharmacies within 5% of 56,127, people within 5 miles from 89% to 94%, exactly 84,414 areas and 331,449,281 people, only the 3 known counties without a site, and the database under 150 MB |
| C8.3 | Plans (once) | Each of the 102 plans finishes within 60 seconds. It picks sites wherever anyone lacks access and the county has a candidate site: Loving (TX), Kalawao (HI) and Buffalo (SD) have none, and pick nothing |
| C8.4 | Back to New York (once) | 5,411 areas. `git diff areas/states_on.txt` shows nothing |
| C8.5 | Independent look (once) | S5: five states picked at random, their row of T8.4 worked out again from the files |

## Rounds

At least 2.

- **Round 1: It works.** T8.1 to T8.5. Checks C8.1 to C8.4.
- **Round 2: A second look (independent).** S5, and S4 for the corrections. Checks C8.1, C8.2 and C8.5.

## Commits

`Check every state, and write down the results`, and `Correct pharmacy positions found by the checks` if there are
any.
