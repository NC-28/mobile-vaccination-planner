# Access + Optimization algorithm

## Overview

Worked example from the test fixtures (16,000 people, 7 areas):

1. **Baseline.** An area is served if an active provider is within the
   radius. 4,500 people are served, which is 28.1%.
2. **Underserved areas.** a4 to a7 (11,500 people) have no access.
3. **Coverage matrix.** For each candidate site, which underserved areas
   it can reach: c1 reaches a4 and a5, c2 reaches a5 and a6, c3 reaches
   a7, and c4 reaches none.
4. **Greedy pick.** c1 goes first (5,500 new people). Second is c3
   (4,000 new people), not c2, because c2's area a5 is already covered
   by c1 and only a6 (2,000) would be new. A scorer that ignores overlap
   would wrongly pick c2 second.
5. **Doses and impact.** Each picked site gets the smallest of: the
   people it reaches, its capacity, and the doses left. c1 gets 3,000
   and c3 gets 500, so 6,500 doses are unused. Coverage goes from 28.1%
   to 87.5% (14,000 of 16,000 people).

## Assumptions

- Geographic access only, not medical need.
- Each area is one point (its center).
- Only active providers count.
- A site counts a whole area as covered, even if the doses only partly
  cover it.
- A mobile unit visits one site on every day it works. `max_sites` is all
  those days added up, worked out before the optimizer runs (see
  `docs/access_contract.md`).

## Known limits

- The greedy pick is not guaranteed to be the best possible answer.
- Site selection ignores capacity, except that a site with none is left
  out. A high-gain site with a tiny capacity still uses up one of the
  `max_sites` slots.
- The coverage matrix cache ignores population, because population does
  not change which areas a site can reach.

## Inputs and outputs

See `docs/access_contract.md`.

## Running the tests and the benchmark

    make -C access tests
    python3 -m access.benchmark