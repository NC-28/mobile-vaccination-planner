# Sites you add yourself

A person with an account can add vaccination sites and candidate sites of their own. Today they set a site's point on
a map, and the site is measured in a straight line. Afterwards they type its address, and the API finds the point and
measures the site by road, both with Google, when it's saved. When Google can't answer, the map and the straight lines
are still there.

## What changes

| | Today | Afterwards |
| --- | --- | --- |
| How a site gets its point | Set on a map, or typed as latitude and longitude | Found from its address by Google's Geocoding API, when it's saved. The map is still there, folded, for when Google can't find it |
| Its address | Optional | Needed, unless the point is set on the map |
| Its distances to the areas | In a straight line, worked out at every request | By road, from Google's Routes API, when it's saved, and kept with the site |
| When Google can't answer | | For the address, the form opens the map to set the point. For the distances, straight lines, and the page says so |
| Sites added before | | They keep their point. Their distances stay straight lines until they're saved again |
| A unit's base | Set on a map | The same |

## Finding the address

The API asks Google for the address as the person typed it, with the county and the state added. So "38 Hawley St",
typed on Broome's page, goes out as "38 Hawley St, Broome County, NY". Tried on 2026-12-21 with the demo key: alone, it
found a Hawley Street in Northampton, Massachusetts, at the street's middle. With the county, it found the building. A
whole address with the county added found the same point.

| What | Value |
| --- | --- |
| Address | `https://geocode.googleapis.com/v4/geocode/address/<the address>`, by GET, with the address encoded for a URL |
| Header | `X-Goog-Api-Key` |
| Answer | `results`, best first. Each has `location` with `latitude` and `longitude`, `granularity`, such as `ROOFTOP`, and `formattedAddress`, such as `38 Hawley St, Binghamton, NY 13901, USA` |

The first result is used if:

- it's more than a town or a postal code: its `granularity` isn't `APPROXIMATE`
- its point passes the check that every site has today: within 100 km of the county's center or of one of its areas

The save's answer has the address that Google found, and the page shows it, so the person sees where the site went.
What's kept is the address as typed, and the point.

When Google can't find it, the save is refused, and the form opens the map, with the reason:

| Why | Google's answer |
| --- | --- |
| No key in the API's settings | None: nothing is sent |
| The day's 100 requests are used up | 429 |
| No result, or only a town or a postal code | 200, but unusable |
| The point is more than 100 km from the county | 200, somewhere else |
| Any other error, or no answer within 10 seconds | Anything else |

A point set on the map is used as it is, and nothing is asked for the address then. Changing a site's address finds its
point again, unless a point is sent with it.

## Measuring it by road

When a site is saved with a new point, found or set, the API measures its road km from the areas around it that it
could reach before their nearest pharmacy: those whose straight line to it is shorter than their nearest pharmacy by
road, and than 25 km. No other area's answer can change because of it, at any radius, for the reason in
[method.md](method.md#whats-kept-and-why-thats-enough). For a candidate site, only the areas of its county count, since
a campaign only uses the candidate sites of its own county. For a vaccination site, those of every county, since it
can give access across the county line, as today.

Google's Route Matrix would answer this in one request, but the demo key can't use it. So the API asks the Routes API
of [routes.md](routes.md) for one route: from the first area to the site, on to the second area, back to the site, and
so on. The first leg, the third and the fifth are each area's own drive to the site, and the others only lead to the
next area. A route has at most 25 stops in between, so one request takes 13 areas. Tried on 2026-12-21 with three
areas around one place in Broome: one request, and drives of 4.72, 3.81 and 3.15 km, against 2.67, 2.46 and 1.79 km in
a straight line.

Each km is the leg's, or the straight line if that's longer, rounded up to the meter, as in the build. Two things
differ from the build's road km: Google's leg is the fastest drive, not the shortest, and it starts on the road,
without the walk to it. So a site of a person's own can come out a little farther than the build would make it.

**How many areas.** Worked out on 2026-12-21 from the repo's files, for each of New York's 7,946 candidate sites as if
a person had added a site there, with each area's nearest pharmacy at 1.4 times its straight line, about the middle
that was measured in Broome and Brooklyn: 3 areas in the middle, and 16 at most. That's one request, two for 14 of
them, and none for about 300, where every area around has a pharmacy nearer. With twice the straight line, the most
was 28 areas, three requests. A site takes at most 4 requests, nearest areas first. Areas past those would count in a
straight line.

**What's kept.** With the site, its road km: one `{area, km}` for each area measured. The site counts for an area by
its road km if the area is in them, and by its straight line if not. That's safe: an area that wasn't measured had its
nearest pharmacy nearer than the site's straight line, so the site can't change its answer. If a refresh makes that
pharmacy farther, the straight line counts until the site is saved again, and it's never longer than the road.

**When Google can't answer** one of its requests, for one of the reasons in
[routes.md](routes.md#when-google-cant-answer), the site is saved anyway, without road km, so it counts in a straight
line everywhere, as today. The save's answer says why, and the list of sites says which of a person's sites are in a
straight line. Saving one again, even without a change, measures it again.

## How access uses them

- An own vaccination site gives an area access when it's open, and its distance to the area, by road or in a straight
  line as above, is within the radius.
- An own candidate site reaches an area without access the same way.
- Only for their owner, as today.

## How far the 100 a day go

| Google's API | Each day | What a site takes |
| --- | --- | --- |
| Geocoding | 100, its own | One request, when it's added by its address or its address changes |
| Routes | 100, shared with the routes of units | One, rarely two, when its point is new |

Adding 20 sites in a day takes 20 of each. When either runs out, the map or the straight lines stand in until the next
day.

## What it leaves out

- Measuring a site again by itself. One that Google couldn't measure stays in a straight line until it's saved again.
- Showing where Google put a site before it's saved. The save says what Google found, and the site can be moved on the
  map afterwards.
- A unit's base by its address. It stays on the map.
- The loaded sites' addresses. Their points come from their sources.

## Privacy

Google gets the address as typed, with the county and the state, the site's point, and the points of the areas around
it, when a site is saved. No username, and no name of a site. The page "Privacy and terms" says so.

## Keeping what Google answers

A route asks Google each time it's shown, and keeps nothing ([routes.md](routes.md)). A site can't work that way: it
needs its point at every request, and asking for its road km at every view would use up the 100 a day in a few views.
So a site keeps the point that Google found and its road km for as long as it exists. Google's terms don't allow
keeping its answers for good. The owner asked for sites by address and by road on 2026-12-21, for this personal
project, as with the demo key.
