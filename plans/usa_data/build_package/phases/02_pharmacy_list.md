# Phase 2: The pharmacy list

The first half of the new build step: which pharmacies are open, with their names, addresses and kinds. Phase 3
adds where they are. Nothing in the app changes yet.

**Read first:** [pharmacies.md](../../pharmacies.md), all of it. "Pharmacies" in [sources.md](../../sources.md),
and "The build step is new" and "The pharmacy file" in [storage.md](../../storage.md).

## Tasks

- **T2.1 The build step.** A new module `vaccination_sites/build.py`, run as
  `python -m vaccination_sites.build --cache tmp/cache`. Python's standard library only. A step that looks things up
  keeps what it found in the cache folder, and stops by itself after 9 minutes. Run again, it goes on where it
  stopped. In this phase it makes the list. Phase 3 adds the coordinates and writes the file.
- **T2.2 Which pharmacies are open.** Find the newest "Monthly Prescription Drug Plan Formulary and Pharmacy Network
  Information" in CMS's catalog, https://data.cms.gov/data.json. Read the first 8 MB of each of its six
  `pharmacy networks file ... part N.zip` with HTTP ranges, as sources.md describes. Keep every pharmacy with
  `PHARMACY_RETAIL` = `Y`. The provider ID (NPI) is `PHARMACY_NUMBER` without its leading `10`. Check that every number
  starts with `10`, and that the rest is a valid NPI by its check digit.
- **T2.3 Names, addresses and kinds.** Stream the newest monthly file of the provider registry (NPPES), and keep the
  rows of those IDs only: the columns of sources.md, from `npidata_pfile_*.csv`, and the shop names from
  `othername_pfile_*.csv`. Never save the whole file.
- **T2.4 The rules.** Step 3 of pharmacies.md, in its order, counting what each rule leaves out. Also leave out
  addresses outside the 50 states and DC: Puerto Rico comes later.
- **T2.5 One for each shop.** The shop name (type 3, "doing business as") if there is one, else the legal name. The
  practice address, with the first five digits of the ZIP code. When the same name is at the same address twice,
  keep the one with the lowest ID.
- **T2.6 The result.** The list goes into the cache for phase 3, not into the repo yet. Print the counts: read, found
  in the registry, left out by each rule, kept, and kept by state.
- **T2.7 Tests.** Each rule with a few rows typed into the test, in the order of pharmacies.md: a person, a
  deactivated ID, a nursing home pharmacy that also says retail, the same from Genoa, a pharmacist's shop, a tribal
  pharmacy, a doctor's office. The check digit, with a real NPI and one with a digit changed. The name and the
  address. The test rows use the real column names of the two files.

## Checks

The numbers of 2026-12-17 are in brackets. Newer files may give other numbers, within the ranges.

| ID | What | How, and when it passes |
| --- | --- | --- |
| C2.1 | The drug plan file (once) | Retail pharmacies read: 65,800 to 69,900 (67,848). Every number is `10` and a valid NPI |
| C2.2 | The registry (once) | At least 99.9% of them are in it (all) |
| C2.3 | The rules (once) | Kept in the 50 states and DC: 55,400 to 58,800 (57,088). Each rule leaves out within 10% of the count in pharmacies.md. Outside the 50 states and DC: about 1,130, the 54 of pharmacies.md and Puerto Rico's 1,072 |
| C2.4 | Against the industry's count (once) | Kept is within 5% of 56,127 |
| C2.5 | No Rite Aid (once) | No pharmacy whose legal name has "RITE AID" as a word, or is "ECKERD CORPORATION", and no shop name that starts with "RITE AID". The check prints what it found: nothing |
| C2.6 | New York's official list (once) | Download it as sources.md says, without keeping it. Of its pharmacies without Rite Aid: at least 99% are in the plan file (99.2%), and at least 96% are kept (96.7%). By ID |
| C2.7 | Nothing personal (once) | No person (`Entity Type Code` 1) is kept, and the list has only the columns of storage.md. S6 |
| C2.8 | Reading the registry (once) | Under 10 minutes, or it went on after it stopped. The version is noted |
| C2.9 | Tests | S1 |
| C2.10 | Independent review (once) | S4 |
| C2.11 | The numbers (once) | S5: from the cache's two files, its own count of the pharmacies kept, by rule and by state |

## Rounds

At least 3.

- **Round 1: It works.** T2.1 to T2.7. Checks C2.1 to C2.9.
- **Round 2: It holds (independent).** S4, and break it on purpose: an NPI with one digit changed, a shop name only in
  the second file, the rules in another order, a stop after 9 minutes in the middle of the registry. Checks C2.5, C2.7,
  C2.9 and C2.10.
- **Round 3: The numbers are right (independent).** S5. Checks C2.1 to C2.4, C2.6 and C2.11.

## Commits

`Build the list of open pharmacies from Medicare's drug plans and the provider registry`.
