# The whole USA: data plan

Today the app only plans for New York State. This plan extends its data to the other 49
states and Washington, DC. It's about the data and the backend. The frontend comes later.

**Status:** planned on 2026-12-17, and built from 2026-12-19 to 2026-12-21, on the branch
`worktree-usa-data`: phases 1 to 5 of the [rollout](rollout.md), and the checks of every state, with
their [results](states.md#checked-on-2026-12-21). Merged on 2026-12-21, and loaded into the live database the
same day. Only New York is on. What is left: [rollout.md](rollout.md).

## Goal

A planner can pick any county in the country and get the same kind of plan that a New
York county gets today: who has no vaccination site nearby, where clinics should go, and
what the campaign would change.

A state is complete when it has all of these, and passes the [checks](checks.md):

1. every area with its population
2. every open retail pharmacy, with a correct position
3. its schools, colleges, libraries, town halls and community centers

## In numbers

| | New York, before this build | Whole country, built |
| --- | --- | --- |
| States | New York | 50, and Washington, DC |
| Counties | 62 | 3,143 |
| Areas | 5,411 | 84,414 |
| People | 20 million | 331 million |
| Pharmacies | 4,208 | 56,061 with a position |
| Candidate sites | 7,240 | 151,463 |
| Database, of 512 MB that are free | 5.5 MB | 85.5 MB |
| Cost | $0 | $0 |

## The design in short

1. **One method for every state.** The sources are national. A state's own lists are only
   used to check the result.
2. **Areas** stay as they are: the 2020 Census, one file for each state.
3. **Pharmacies** are the ones that Medicare's drug plans work with this month. Their
   names and addresses come from the federal registry, which alone has too many closed
   ones.
4. **Coordinates** for them come from three free tools, one after the other.
5. **Candidate sites** come from five national lists, which already have coordinates.
6. **A new build step** turns the big downloads into small files in the repo. The app never
   needs the internet for its data, as today.
7. **Everything is loaded at once, but a state only shows up when it's on.** The app offers
   a county once its areas are in the database, so a short list of states controls the
   rollout.
8. **Every state passes the same checks** before it's turned on. If one fails, the others go
   on without it.

```mermaid
flowchart LR
    C["Census<br/>areas"] --> F
    M["Medicare and registry<br/>pharmacies"] --> B["Build step<br/>coordinates, rules"]
    N["Schools, colleges, libraries,<br/>town halls, community centers"] --> B
    B --> K{"Checks"} --> F["Files in the repo"]
    F --> L["make load_data"] --> D[("MongoDB")]
    S["List of states<br/>that are on"] --> L
    D --> A["The app, as it is"]
```

## The documents

| Read | To find out |
| --- | --- |
| [sources.md](sources.md) | Where each kind of data comes from, its format, how recent it is, and what could replace it |
| [areas.md](areas.md) | States, counties and areas, and the special cases among them |
| [pharmacies.md](pharmacies.md) | Which pharmacies count, how good the list is, and what changes for New York |
| [coordinates.md](coordinates.md) | How an address gets its position, and what to do when two tools disagree |
| [candidate_sites.md](candidate_sites.md) | The rules for the five kinds of buildings |
| [storage.md](storage.md) | The files in the repo, the database, loading and refreshes |
| [backend_changes.md](backend_changes.md) | What assumes New York today, and what stays |
| [checks.md](checks.md) | How to know that a state is complete and correct |
| [states.md](states.md) | The numbers of every state |
| [rollout.md](rollout.md) | The phases, the order of the states, and the risks |
| [build_package/](build_package/README.md) | The package for a `/goal` run that builds phases 1 to 5 of the rollout, and checks every state |

## Decisions

All made on 2026-12-17.

| Question | Answer | Why |
| --- | --- | --- |
| Which database? | MongoDB, as now | It fits into the free plan, and finds places by distance |
| How big is one plan? | One county, as now | The campaign, the optimizer and the routes are built for it |
| The population of which year? | 2020 | The latest full count |
| The federal pharmacy registry alone? | No, with Medicare's drug plans | It still lists 847 closed Rite Aid and Eckerd stores in New York alone |
| Paid services? | None | The free ones cover everything |
| Does New York switch to the national sources too? | Yes | One method and one refresh for every state, so that they can be compared. Broome and the sample campaign stay the same, but 16 of the 62 counties change by 1 point or more |
| Do the repo's files only keep the rows and columns that are used, where the original is too big or names people? | Yes | The two pharmacy files are 1.1 and 2.3 GB, and GitHub takes 100 MB at most. All other downloads stay unchanged |
| Do tribal and Indian Health Service pharmacies count as access? | Yes, all 260 | They only serve their own patients, but on reservations those are most of the people. Without them, reservations would show up as having less access than they do |
| How often are pharmacies refreshed? | Every 3 months | About 1% close in that time |
| Is Puerto Rico part of it? | Later | Only about half of its pharmacies could be located. It needs another tool for addresses first |
| When do other states go live? | Once the frontend can pick a state | Until then they're tested locally. Today's picker would be one list with thousands of counties |
