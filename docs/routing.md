# Routing

How the sites the optimizer chose are split among the mobile units, and when
each unit visits its sites. The code is in `routing/`. It takes plain data
and never touches the database. `deployments/route.py` gives it the stored units
and sites, for `GET /deployments/<id>/route`.

A route isn't saved. Each request works it out with the units and the sites'
opening hours as they are then. The sites and their doses are the saved ones, so
a site that was deleted since is still visited, as one without opening hours.

## Rules

1. **Which units go.** The ones the campaign names. One that was deleted or
   can't be sent out since stays home, and its sites go to the others.
2. **Who takes which site.** A unit can take a site if it has enough doses left
   for it, and a day: one site a day, between the campaign's first and last day,
   when it works and the site is open. The sites it already has need days too,
   so it can't take two that are both only open on the same one. The site that
   the fewest units can take goes first, then the one with the most doses. So a
   site that's hard to place doesn't end up without a unit because easier ones
   took the room. It goes to the unit with the most doses left. Between equals,
   the unit and the site nearest each other go first, counting from the unit's
   last site, or from its base if it has none yet.
3. **Visit order.** From its base, a unit always goes to the nearest of the
   sites it has left.
4. **Schedule.** A unit visits one site a day, on the days it works, from the
   campaign's first day. If the next site in its order is closed that day, it
   goes to the next one that's open, and the closed one waits. A site also waits
   if going there now would leave another one without a day. A visit lasts as
   long as the unit works and the site is open.

A site without opening hours counts as always open. A site that no unit can
take is listed with the reason: none of the campaign's units can be sent out,
none of them works while it's open during the campaign, or those that could go
have no day left or too few doses left.

## Example

Broome County with 1,500 doses, from Monday 11 to Tuesday 12 January 2027, and
three units of 500 doses based at Binghamton City Hall, working Monday to
Friday. They can visit six sites, with 250 doses at each:

| Unit | Monday 11 January | Tuesday 12 January |
| --- | --- | --- |
| Van 1 | F P Donnelly School | Harpursville Junior-Senior High School |
| Van 2 | Glenwood Elementary School | Maine Memorial School |
| Van 3 | Chenango Forks Elementary School | Mary Wilcox Memorial Library |

They drive 86 km in all. If one of the units breaks down, the Harpursville
school and the library get no visit, since the other two carry 1,000 doses. If
those two carried 750 each, they would have the doses but no day left, until the
campaign is made a day longer. If F P Donnelly School were only open on
Wednesdays, it would get no visit either. With Friday as the last day, it would
be visited on the 13th.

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
  split would have given every site a unit. This happens in under 1% of random
  cases where the sites' doses differ, and in none where all get the same doses,
  or the last one fewer because they ran out. Plans with the loaded data are like
  that.
- The units drive about 16% farther than with the shortest split that gives
  them the same doses (30 New York counties, three units of 500 doses).
- A site isn't shared: one that needs more doses than any unit carries is
  unassigned.
- Each campaign is planned by itself. Two that send out the same unit on the same
  day both count on it.
- The optimizer only knows how many days the units work and how many doses they
  carry in all. It doesn't know which unit can take which site, and doesn't look
  at opening hours. So it can choose a site that no unit visits, when the units
  are uneven or the site is closed then. Its coverage counts that site too.
