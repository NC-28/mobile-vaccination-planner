# Routing

How the sites the optimizer chose are split among the mobile units, and the
order each unit visits them in. The code is in `routing/`. It takes plain data
and never touches the database.

## Rules

1. **Which units go.** A campaign says how many units it can use, not which.
   Of the active ones, those that carry the most doses go. Between equals, it's
   the one based nearest to a chosen site.
2. **Who takes which site.** The site with the most doses goes first, to the
   unit with the most doses left. Between equals, the unit and the site nearest
   each other go first, counting from the unit's last site, or from its base if
   it has none yet. So a big site doesn't end up without a unit because smaller
   ones took the room, and units with equal capacity get equal work.
3. **Visit order.** From its base, a unit always goes to the nearest of the
   sites it has left.

A site that no unit has enough doses left for is listed as unassigned.

## Example

Broome County with 1,500 doses and 6 sites, so 250 doses at each, and three
units of 500 doses based at Binghamton City Hall:

| Unit | First visit | Second visit |
| --- | --- | --- |
| Van 1 | F P Donnelly School | Harpursville Junior-Senior High School |
| Van 2 | Glenwood Elementary School | Maine Memorial School |
| Van 3 | Chenango Forks Elementary School | Mary Wilcox Memorial Library |

They drive 86 km in all. With only two of these units, the Harpursville school
and the library are left unassigned, since two units carry 1,000 doses.

## Assumptions

- A unit's dose capacity is for the whole campaign: it doesn't restock.
- Distances are in a straight line, like the service radius. Roads are longer.
- The trip home after the last visit isn't counted.

## Known limits

- The split isn't always the best one. When every site gets the same doses, or
  the last one gets fewer because they ran out, no site is left out that could
  have had a unit. Plans with the loaded data are like that. When the doses
  differ more, it happens in about 2% of random cases.
- The units drive about 16% farther than with the shortest split that gives
  them the same doses (30 New York counties, three units of 500 doses).
- A site isn't shared: one that needs more doses than any unit carries is
  unassigned.
- The optimizer doesn't know what the units can carry. Its coverage counts
  every chosen site, even one that ends up unassigned.
