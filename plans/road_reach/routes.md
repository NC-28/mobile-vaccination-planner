# Routes by road

What a unit's route says, where its road km come from, and what happens when Google doesn't answer. Reach is
measured by road ahead of time ([method.md](method.md)); a route can't be, since a unit's base is any point that a
person picks and its stops change with every plan. So the route asks when it's shown.

## What changes

| | Today | Afterwards |
| --- | --- | --- |
| The km between a unit's stops | In a straight line: from its base to the first stop, then from stop to stop | By road, from Google's Routes API, with each leg's drive time |
| A unit's whole route | "500 doses, 29.8 km in a straight line" | "500 doses, 34.1 km by road, 52 minutes of driving" |
| When Google can't answer | | In a straight line, as today, and the route says why |
| Who goes where, and the order of stops | The rules of [docs/routing.md](../../docs/routing.md), in a straight line | The same |
| The trip home | Not counted | The same |

The order of stops stays the nearest next one in a straight line. Ordering them by road would take a second request
for each unit. The legs are then measured by road in that order.

## Where it comes from

- **Google's Routes API,** `computeRoutes`, for driving, without traffic. The API asks it, never the browser, with the
  key `GOOGLE_MAPS_API_KEY` from its own settings. The key never reaches the pages.
- **One request for each unit,** each time its route is shown: the base, then its stops in order. Up to 25 stops
  between the first point and the last fit in one request, so a longer route takes one more for each 25 stops.
- **The key is Google's demo key,** with 100 requests a day for the Routes API at no charge. It renews every 24 hours.
- **Nothing of a route is kept.** A route isn't saved today either: it's worked out each time it's asked for.
- **Sites that people add use the same request** when they're saved, to measure their road km, which they keep
  ([own_sites.md](own_sites.md#measuring-it-by-road)).
- **Tried on 2026-12-21** with the demo key and 12 places in Broome: one request, every leg with its km and drive time,
  7% to 61% longer than in a straight line.

The request, as tried:

| What | Value |
| --- | --- |
| Address | `https://routes.googleapis.com/directions/v2:computeRoutes`, by POST |
| Headers | `X-Goog-Api-Key`, and `X-Goog-FieldMask: routes.legs.distanceMeters,routes.legs.duration` |
| Body | `origin`, `destination` and `intermediates`, each `{location: {latLng: {latitude, longitude}}}`, with `travelMode: DRIVE` and `routingPreference: TRAFFIC_UNAWARE` |
| Answer | `routes[0].legs`, one for each leg in order, each with `distanceMeters` and `duration`, such as `"938s"` |

## When Google can't answer

That unit's route is measured in a straight line, as today, and says why:

| Why | Google's answer |
| --- | --- |
| No key in the API's settings | None: nothing is sent |
| The day's 100 requests are used up | 429 |
| Any other error, or no answer within 10 seconds | Anything else |
| The answer doesn't have one leg for each step | 200, but unusable |

The other units of the same plan may still be by road. Nothing fails because of Google, and nothing is retried.

## How far the 100 go

A route shown on the Results page or on the printed sheets takes one request for each of its units. With three units,
that's about 33 a day. A site that someone saves with a new point takes one more, rarely two
([own_sites.md](own_sites.md#how-far-the-100-a-day-go)). A personal project that few people open stays far below that.
When they're used up, routes are straight lines until the next day.

## What it leaves out

- The order of stops by road, as above.
- Lines along the roads on the plan's map. The map still shows the stops, numbered.
- Traffic, tolls and ferries' timetables.
- Keeping Google's answers: they'd save requests, but Google's terms don't allow it.

## Privacy

Google gets the points of a unit's base and its stops whenever a route is shown, and nothing else: no username, no
name of a site. The page "Privacy and terms" says so, with Google's privacy policy among the rules of the services that
see something.

## If Google changes the demo key

Google may cut the demo key's limit, or end it, at any time. Routes are then straight lines, and new sites are set on
the map and measured in a straight line, until the setting holds another key. A key with billing behind it works the
same way, with 10,000 requests a month at no charge.
