# Routing

How the sites the optimizer chose are split among the mobile units, and when
each unit visits its sites. The code is in `routing/`. It takes plain data
and never touches the database. `deployments/route.py` gives it the stored units
and sites, for `GET /deployments/<id>/route`.

A route isn't saved. Each request works it out with the units and the sites'
opening hours as they are then. The sites and their doses are the saved ones, so
a site that was deleted since is still visited, as one without opening hours.

## Rules

1. **Which units go.** A campaign says how many units it can use, not which.
   Of the active ones, those that carry the most doses go. Between equals, it's
   the one based nearest to a chosen site.
2. **Who takes which site.** A unit can take a site if it has enough doses left
   and works at some time the site is open. The site that the fewest units can
   take goes first, then the one with the most doses. So a site that's hard to
   place doesn't end up without a unit because easier ones took the room. It
   goes to the unit with the most doses left. Between equals, the unit and the
   site nearest each other go first, counting from the unit's last site, or
   from its base if it has none yet.
3. **Visit order.** From its base, a unit always goes to the nearest of the
   sites it has left.
4. **Schedule.** A unit visits one site a day, on the days it works, starting
   on the Monday of week 1. If the next site in its order is closed that day,
   it goes to the next one that's open, and the closed one waits. A visit lasts
   as long as the unit works and the site is open. Campaigns have no start
   date, so there are only weeks and days.

A site without opening hours counts as always open. A site that no unit can
take is listed with the reason: no unit is active, none of those sent out works
while it's open, or those that could go have too few doses left.

## Example

Broome County with 1,500 doses and 6 sites, so 250 doses at each, and three
units of 500 doses based at Binghamton City Hall, working Monday to Friday:

| Unit | Monday | Tuesday |
| --- | --- | --- |
| Van 1 | F P Donnelly School | Harpursville Junior-Senior High School |
| Van 2 | Glenwood Elementary School | Maine Memorial School |
| Van 3 | Chenango Forks Elementary School | Mary Wilcox Memorial Library |

They drive 86 km in all. With only two of these units, the Harpursville school
and the library get no visit, since two units carry 1,000 doses. Two units of
750 doses visit all six sites by Wednesday. If F P Donnelly School were only
open on Wednesdays, its unit would visit its other sites first.

## Assumptions

- A visit takes a unit's whole day, however few doses the site gets. A site's
  250 doses are what a mobile clinic gives in a day (see
  `candidate_sites/README.md`). They count as given even if the unit works and
  the site is open at the same time for only part of the day.
- A unit's dose capacity is for the whole campaign: it doesn't restock.
- Distances are in a straight line, like the service radius. Roads are longer.
- The trip home after the last visit isn't counted.

## Known limits

- The split isn't always the best one: a site can be left out although another
  split would have given every site a unit. This happens in about 2% of random
  cases where the sites' doses differ. It can't happen when no site has opening
  hours and all get the same doses, or the last one fewer because they ran out.
  Plans with the loaded data are like that.
- The units are picked before their hours are looked at. If a campaign uses only
  some of the active ones, a site can be closed whenever those work, although
  another unit could go.
- The units drive about 16% farther than with the shortest split that gives
  them the same doses (30 New York counties, three units of 500 doses).
- A site isn't shared: one that needs more doses than any unit carries is
  unassigned.
- The optimizer doesn't know what the units can carry. Its coverage counts
  every chosen site, even one that no unit visits.
