# Pharmacies

Retail pharmacies stand in for the places where people can already get a vaccine, as
they do today. They decide who counts as having access, so this is the part where
mistakes matter most:

- a closed pharmacy that's still on the map hides people who have no access
- a missing pharmacy sends a clinic to people who don't need it

This is also the part that changes the most. New York's list comes from the state,
and no such list exists for the whole country.

## The method

No single source has everything, so three are put together:

```mermaid
flowchart LR
    P["Medicare's drug plans<br/>which pharmacies are open"] --> J["Joined by provider ID"]
    R["Federal provider registry<br/>name, address, type"] --> J
    J --> T["Leave out the ones<br/>that aren't open to the public"]
    T --> C["Coordinates and county<br/>(coordinates.md)"]
    C --> F["One small file<br/>in the repo"]
```

The sources are described in [sources.md](sources.md#pharmacies).

### 1. Which pharmacies are open

Take every pharmacy that at least one drug plan lists as a retail outlet
(`PHARMACY_RETAIL` is `Y`). The plans are updated every two weeks, and a closed
pharmacy drops out. Cut the leading `10` off `PHARMACY_NUMBER` to get the provider ID (NPI).

On 2026-12-17 that gave 67,848 different pharmacies.

### 2. Name and address

Look each ID up in the registry's monthly file. All 67,848 were in it.

- **Name:** the shop name (type 3, "doing business as", in the second file), since the
  legal name is often a company nobody knows: "Wal-Mart Stores East LP" is "Walmart
  Pharmacy 10-5087". 55,801 have one that isn't empty. The others go by their legal name.
  Of several shop names, the newest counts, by the date the registry gives
  it: the old ones stay in the registry. Of names from the same date, the
  one that sorts last, and an empty name is none. Found while building: 11 stores
  that Walgreens took over from Rite Aid still had their "Rite Aid" name
  first, and 2 had no other. A shop name that starts with "Rite Aid" gives
  way to the legal name, since that chain closed all its stores in 2025.
- **Address:** the practice location, never the mailing address. Only the first five
  digits of the ZIP code.

### 3. Which kinds count

The registry gives each pharmacy up to 15 types, one of them the main one. The rules,
in this order:

| | Rule | Left out |
| --- | --- | --- |
| 1 | Leave out a person, and an ID that was deactivated | 115 |
| 2 | Leave out an address outside the states, DC and Puerto Rico | 54 |
| 3 | Leave out these main types: hospitals (codes starting with `28`), pharmacies in an institution (`3336I0012X`), by mail (`3336M0002X`), for home infusion (`3336H0001X`), nuclear (`3336N0007X`) and military (`332000000X`) | 960 |
| 4 | Leave out long-term care as the main type (`3336L0003X`), unless it also says retail and isn't one of the companies that only serve institutions: Genoa Healthcare, HealthDirect, PharMerica (also as Pharmacy Corporation of America), Omnicare and Polaris | 5,636 |
| 5 | Keep it if any of its types is retail (`3336C0003X`), pharmacy (`333600000X`) or pharmacist (`183500000X`), or if it's a tribal or Indian Health Service pharmacy (`332800000X`) | |
| 6 | Leave out the rest. Most are doctors' offices that hand out medicine | 2,947 |

58,136 are left: 57,088 in the states and DC, and 1,048 in Puerto Rico.

Why rules 4 and 5 are like that:

- **Pharmacist:** about 400 shops registered themselves under the type that's meant for
  a person. Leaving them out would lose, for example, the one in Belmont, New York, which
  has no other within a kilometer.
- **Long-term care:** most of these only deliver to nursing homes and the like. 1,051
  also say retail, but 671 of those belong to Genoa, whose pharmacies are inside mental
  health clinics. The rule keeps 353, many of them ordinary shops that also deliver.
- **Tribal and Indian Health Service:** there are 260, and in Alaska they're a fifth of
  all pharmacies. They serve their own patients, not everyone, but on a reservation
  those are most of the people. So it was [decided](README.md#decisions) that they count.

### 4. Coordinates and county

See [coordinates.md](coordinates.md).

### 5. The record

The record in the database stays as it is today:

| Field | Comes from |
| --- | --- |
| `name` | The shop name, or else the legal name |
| `address` | Street, city, state and ZIP code in one line |
| `location` | [coordinates.md](coordinates.md) |
| `county_fips`, `state_fips` | The county that the coordinates are in |
| `capacity` | 100, as now. The optimizer doesn't use it |
| `active` | True |

When the same name is at the same address twice, keep one: 104 on 2026-12-19, comparing
the name, street, city, state and ZIP code. Different pharmacies at one address all stay:
242 addresses, by street and ZIP code, have more than one.

Pharmacies are loaded for the whole country in one go, also while only some states are
on. An area near a state line needs the pharmacies on the other side. This replaces
today's rule that keeps out-of-state pharmacies within 10 km of New York.

## How good it is

Compared on 2026-12-17 with every official list that could be used:

| Compared with | It has | In the plan file | Left after the rules |
| --- | --- | --- | --- |
| New York's Medicaid list, by provider ID | 4,166 | 99.2% | 96.7% |
| Texas's list, chain stores | 2,974 | 98.3% | 97.8% |
| Texas's list, independent stores | 1,461 | 89.0% | 87.9% |
| Connecticut's list, which also has nursing-home and infusion pharmacies | 628 | 95.5% | 89.0% |
| Delaware's retail list, only by ZIP code | 112 | | 96% |

Two checks on the whole:

- **The number is right.** 57,088, against the industry's own count of
  [56,127 for 2026](https://www.pcmanet.org/the-state-of-the-pharmacy-market/). That's
  1.7% more.
- **The result is plausible.** 92.1% of people live within 5 miles of one, in a straight
  line. A [2022 study](https://pubmed.ncbi.nlm.nih.gov/35965233/) found 88.9% by road,
  which is always longer.

No store of Rite Aid or Eckerd is left. The registry alone still has 847 of them in
New York.

The other way around, 96.5% of the Connecticut pharmacies kept are on the state's
list, and 95.2% of the Texas ones have an active license there. Many of the rest are the
same pharmacy with its address written in another way.

## Known weak spots

- **Independent pharmacies.** About 1 in 10 of Texas's aren't in any drug plan seen. A
  pharmacy without a contract with Medicare's plans can't be found this way.
- **It doesn't prove that a pharmacy gives vaccines.** The app makes that assumption
  today too.
- **Rural positions.** See [coordinates.md](coordinates.md#what-a-wrong-position-does).
- **Names from the same date.** Of several shop names from a pharmacy's newest date, the
  one that sorts last counts. For 67 CVS stores in Schnucks supermarkets, that's their old
  name, "SCHNUCKS PHARMACY". A name changes nothing in who has access.

## What changes for New York

New York switches to the same method, with the state's list only as a check:

| | Today | Then |
| --- | --- | --- |
| Pharmacies in New York | 4,186 | 4,718 |
| Counties whose share of people with access stays within 1 point | | 46 of 62 |
| Broome, before the sample campaign | 77.35% | 77.35% |
| Broome, after it | 93.67% | 93.67% |

So the sample campaign and the README's numbers stay right. Some rural counties change
a lot, since one pharmacy more or less decides there: Sullivan goes from 46% to 63%,
Yates from 46% to 60%, Clinton from 57% to 46% and Seneca from 75% to 64%.

Part of that corrects today's data. Six stores in Clinton and Fulton, two of the
counties that change, are also mapped on OpenStreetMap. The new position fits better
for three of them, equally well for two, and worse for one: a store in Champlain that it
puts 3.4 km off.

## Keeping it up to date

Every three months. More than
[2,000 of the country's pharmacies closed in 2025](https://www.drugchannels.net/2026/12/the-k-shaped-pharmacy-shakeout.html),
so a list that's three months old is about 1% off.

1. Get the newest drug plan file and registry file.
2. Build the list again. Only new pharmacies, and ones whose address changed, need
   coordinates. The others keep theirs.
3. A pharmacy that isn't in the plan file anymore goes. If more than 5% of a state's
   pharmacies would go at once, stop and look: the file is more likely wrong than the
   state.
4. Run the [checks](checks.md), then load.
