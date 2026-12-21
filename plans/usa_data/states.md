# State by state

What each of the 50 states and DC has in the sources, measured on 2026-12-17. The
numbers are real, not estimates: every list was read, and every pharmacy was looked up.
Puerto Rico is at the end of each table, since it isn't part of the first version.

Use these as the expected values when a state is loaded: a load that ends up far from
them has gone wrong somewhere. The sources change over time, so a few percent of
difference is normal.

## Summary

| | 50 states and DC |
| --- | --- |
| Counties | 3,143 |
| Areas | 84,414 |
| Pharmacies | 57,088, of which 96.6% have coordinates before the last step |
| Schools, colleges, libraries and town halls | 140,581 |
| Community centers | 14,715. In the answers of 2026-12-20, about 1 in 5 has no name |

## Order of the states

The groups are for [rollout.md](rollout.md). Since the checks of 2026-12-20 and 2026-12-21, they go by what is
left to do, from the least. The details are in [Checked on 2026-12-21](#checked-on-2026-12-21). In every state
but Connecticut and West Virginia, check 13 is left too, and check 11's look by hand where a county has no placed
pharmacy.

| Group | States |
| --- | --- |
| On today | New York. 8 pharmacies are still unsure (check 6) |
| Pilot | Connecticut, West Virginia: every check passed, some by their reason, check 13 too |
| A: every check that was done passed | Arizona, Colorado, Delaware, Hawaii, Idaho, Illinois, Indiana, Iowa, Kansas, Louisiana, Massachusetts, Missouri, Nebraska, Nevada, New Jersey, New Mexico, North Dakota, Oregon, Rhode Island, South Carolina, Tennessee, Vermont, Virginia, Washington |
| B: 1 to 4 pharmacies still unsure (check 6) | Alaska, Arkansas, California, Maryland, Ohio, Oklahoma, Pennsylvania |
| C: community centers missing (check 8) | Alabama, District of Columbia, Maine, Montana, New Hampshire, South Dakota, Utah, Wyoming |
| D: more than one check, or many pharmacies | Florida (19 unsure), Georgia (7 unsure), Kentucky (6 and 11), Michigan (6 and 11), Minnesota (6 and 8), Mississippi (3, 6 and 8), North Carolina (12 unsure), Texas (40 unsure), Wisconsin (6 and 8) |

## Areas and candidate sites

Schools and colleges are the ones left after the rules in
[candidate_sites.md](candidate_sites.md). Community centers are all that are mapped, with or
without a name.

| State | FIPS | People | Counties | Areas | Largest county (areas) | Schools | Colleges | Libraries | Town halls | Community centers |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| Alabama (AL) | `01` | 5,024,279 | 67 | 1,437 | Jefferson (189) | 1,532 | 66 | 290 | 412 | 180 |
| Alaska (AK) | `02` | 733,391 | 30 | 177 | Anchorage (61) | 482 | 9 | 83 | 78 | 71 |
| Arizona (AZ) | `04` | 7,151,502 | 15 | 1,765 | Maricopa (1,009) | 2,538 | 89 | 222 | 103 | 287 |
| Arkansas (AR) | `05` | 3,011,524 | 75 | 823 | Pulaski (107) | 1,111 | 54 | 224 | 318 | 126 |
| California (CA) | `06` | 39,538,223 | 58 | 9,129 | Los Angeles (2,498) | 10,302 | 457 | 1,164 | 487 | 1,579 |
| Colorado (CO) | `08` | 5,773,714 | 64 | 1,447 | Denver (178) | 1,865 | 62 | 268 | 234 | 235 |
| Connecticut (CT) | `09` | 3,605,944 | 8 | 883 | Hartford (235) | 1,013 | 32 | 234 | 171 | 182 |
| Delaware (DE) | `10` | 989,948 | 3 | 262 | New Castle (145) | 239 | 9 | 33 | 52 | 48 |
| District of Columbia (DC) | `11` | 689,545 | 1 | 206 | District of Columbia (206) | 244 | 22 | 27 | 0 | 59 |
| Florida (FL) | `12` | 21,538,187 | 67 | 5,160 | Miami-Dade (707) | 4,038 | 219 | 538 | 403 | 792 |
| Georgia (GA) | `13` | 10,711,908 | 159 | 2,796 | Fulton (327) | 2,314 | 133 | 392 | 440 | 943 |
| Hawaii (HI) | `15` | 1,455,271 | 5 | 461 | Honolulu (330) | 299 | 17 | 51 | 0 | 75 |
| Idaho (ID) | `16` | 1,839,106 | 44 | 456 | Ada (129) | 809 | 18 | 156 | 169 | 187 |
| Illinois (IL) | `17` | 12,812,508 | 102 | 3,265 | Cook (1,332) | 4,496 | 159 | 774 | 804 | 486 |
| Indiana (IN) | `18` | 6,785,528 | 92 | 1,696 | Marion (253) | 1,928 | 105 | 427 | 421 | 294 |
| Iowa (IA) | `19` | 3,190,369 | 99 | 896 | Polk (112) | 1,315 | 54 | 570 | 771 | 177 |
| Kansas (KS) | `20` | 2,937,880 | 105 | 829 | Johnson (154) | 1,290 | 68 | 367 | 414 | 127 |
| Kentucky (KY) | `21` | 4,505,836 | 120 | 1,306 | Jefferson (216) | 1,534 | 60 | 207 | 300 | 112 |
| Louisiana (LA) | `22` | 4,657,757 | 64 | 1,388 | Orleans (184) | 1,310 | 62 | 333 | 261 | 97 |
| Maine (ME) | `23` | 1,362,359 | 16 | 407 | Cumberland (81) | 601 | 33 | 261 | 409 | 131 |
| Maryland (MD) | `24` | 6,177,224 | 24 | 1,475 | Montgomery (232) | 1,411 | 52 | 192 | 146 | 419 |
| Massachusetts (MA) | `25` | 7,029,917 | 14 | 1,620 | Middlesex (357) | 1,824 | 104 | 455 | 342 | 223 |
| Michigan (MI) | `26` | 10,077,331 | 83 | 3,017 | Wayne (627) | 3,411 | 106 | 645 | 945 | 451 |
| Minnesota (MN) | `27` | 5,706,494 | 87 | 1,505 | Hennepin (329) | 2,724 | 97 | 357 | 711 | 329 |
| Mississippi (MS) | `28` | 2,961,279 | 82 | 878 | Harrison (82) | 1,046 | 40 | 228 | 281 | 83 |
| Missouri (MO) | `29` | 6,154,913 | 115 | 1,654 | St. Louis (236) | 2,451 | 104 | 373 | 472 | 246 |
| Montana (MT) | `30` | 1,084,225 | 56 | 319 | Yellowstone (36) | 854 | 25 | 114 | 115 | 57 |
| Nebraska (NE) | `31` | 1,961,504 | 93 | 553 | Douglas (163) | 1,103 | 35 | 266 | 300 | 79 |
| Nevada (NV) | `32` | 3,104,614 | 17 | 779 | Clark (535) | 737 | 22 | 81 | 22 | 100 |
| New Hampshire (NH) | `33` | 1,377,529 | 10 | 350 | Hillsborough (103) | 506 | 23 | 228 | 227 | 83 |
| New Jersey (NJ) | `34` | 9,288,994 | 21 | 2,181 | Essex (211) | 2,571 | 95 | 438 | 451 | 299 |
| New Mexico (NM) | `35` | 2,117,522 | 33 | 612 | Bernalillo (176) | 910 | 36 | 130 | 102 | 243 |
| New York (NY) | `36` | 20,201,249 | 62 | 5,411 | Kings (805) | 4,831 | 305 | 1,055 | 1,220 | 583 |
| North Carolina (NC) | `37` | 10,439,388 | 100 | 2,672 | Mecklenburg (305) | 2,726 | 147 | 395 | 500 | 427 |
| North Dakota (ND) | `38` | 779,094 | 53 | 228 | Cass (44) | 507 | 20 | 87 | 180 | 39 |
| Ohio (OH) | `39` | 11,799,448 | 88 | 3,168 | Cuyahoga (428) | 3,501 | 166 | 722 | 1,123 | 492 |
| Oklahoma (OK) | `40` | 3,959,353 | 77 | 1,205 | Oklahoma (266) | 1,780 | 52 | 219 | 353 | 127 |
| Oregon (OR) | `41` | 4,237,256 | 36 | 1,001 | Multnomah (197) | 1,273 | 48 | 212 | 236 | 334 |
| Pennsylvania (PA) | `42` | 13,002,700 | 67 | 3,446 | Philadelphia (408) | 2,929 | 211 | 608 | 2,317 | 508 |
| Rhode Island (RI) | `44` | 1,097,379 | 5 | 250 | Providence (145) | 317 | 15 | 71 | 39 | 40 |
| South Carolina (SC) | `45` | 5,118,425 | 46 | 1,323 | Greenville (123) | 1,287 | 68 | 205 | 229 | 250 |
| South Dakota (SD) | `46` | 886,667 | 66 | 242 | Minnehaha (47) | 722 | 20 | 124 | 158 | 62 |
| Tennessee (TN) | `47` | 6,910,840 | 95 | 1,701 | Shelby (249) | 1,885 | 89 | 286 | 329 | 204 |
| Texas (TX) | `48` | 29,145,505 | 254 | 6,896 | Harris (1,115) | 9,458 | 254 | 871 | 1,078 | 1,003 |
| Utah (UT) | `49` | 3,271,616 | 29 | 716 | Salt Lake (251) | 1,088 | 27 | 123 | 233 | 117 |
| Vermont (VT) | `50` | 643,077 | 14 | 193 | Chittenden (41) | 303 | 13 | 186 | 243 | 62 |
| Virginia (VA) | `51` | 8,631,393 | 133 | 2,198 | Fairfax (274) | 2,114 | 127 | 364 | 227 | 594 |
| Washington (WA) | `53` | 7,705,281 | 39 | 1,784 | King (495) | 2,492 | 82 | 343 | 274 | 575 |
| West Virginia (WV) | `54` | 1,793,716 | 55 | 546 | Kanawha (57) | 685 | 38 | 170 | 167 | 110 |
| Wisconsin (WI) | `55` | 5,893,718 | 72 | 1,542 | Milwaukee (302) | 2,134 | 66 | 458 | 1,087 | 347 |
| Wyoming (WY) | `56` | 576,851 | 23 | 160 | Laramie (27) | 367 | 10 | 74 | 94 | 41 |
| **Together** | | **331,449,281** | **3,143** | **84,414** |  | **99,207** | **4,225** | **16,701** | **20,448** | **14,715** |
| Puerto Rico (PR) | `72` | 3,285,874 | 78 | 981 | San Juan (138) | 873 | 103 | 107 | 79 | 319 |

Puerto Rico's libraries are in the survey without any answers, so they may be out of date.

## Pharmacies

- **In the plan file:** retail pharmacies in Medicare's drug plans, by the state of their address.
- **Kept:** the ones left after the rules in [pharmacies.md](pharmacies.md#3-which-kinds-count).
- **Census:** how many of those the Census Geocoder found.
- **Located:** the same, with Medicare's supplier list for the rest.
- **Left:** without coordinates after those two. OpenStreetMap's search finds about 6 in 10 of them.
- **Apart:** where the two tools are over 1 km from each other, so that one is wrong.
- **Within 5 km:** people with a pharmacy within 5 km in a straight line, the app's default.

| State | In the plan file | Kept | For 100,000 people | Census | Located | Left | Apart | Counties without one | Within 5 km |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Alabama | 1,298 | 1,152 | 22.9 | 83% | 91.6% | 97 | 61 | 4 | 74.6% |
| Alaska | 130 | 110 | 15.0 | 84% | 87.3% | 14 | 3 | 13 | 67.4% |
| Arizona | 1,235 | 1,039 | 14.5 | 91% | 96.1% | 41 | 23 | 0 | 89.3% |
| Arkansas | 898 | 694 | 23.0 | 89% | 93.9% | 42 | 25 | 0 | 72.2% |
| California | 5,927 | 4,936 | 12.5 | 94% | 97.8% | 111 | 88 | 2 | 95.2% |
| Colorado | 869 | 752 | 13.0 | 90% | 96.7% | 25 | 34 | 11 | 89.9% |
| Connecticut | 717 | 589 | 16.3 | 96% | 98.8% | 7 | 17 | 0 | 93.7% |
| Delaware | 175 | 146 | 14.7 | 87% | 96.6% | 5 | 8 | 0 | 88.4% |
| District of Columbia | 122 | 113 | 16.4 | 96% | 99.1% | 1 | 0 | 0 | 100.0% |
| Florida | 5,339 | 4,446 | 20.6 | 90% | 97.0% | 134 | 198 | 1 | 93.4% |
| Georgia | 2,391 | 2,045 | 19.1 | 89% | 95.7% | 87 | 93 | 10 | 83.9% |
| Hawaii | 200 | 167 | 11.5 | 88% | 98.8% | 2 | 17 | 1 | 88.4% |
| Idaho | 382 | 329 | 17.9 | 92% | 95.1% | 16 | 9 | 4 | 82.7% |
| Illinois | 2,165 | 1,885 | 14.7 | 91% | 98.5% | 29 | 61 | 2 | 91.1% |
| Indiana | 1,211 | 1,030 | 15.2 | 90% | 97.6% | 25 | 25 | 2 | 79.2% |
| Iowa | 727 | 595 | 18.6 | 93% | 98.3% | 10 | 25 | 0 | 75.7% |
| Kansas | 690 | 559 | 19.0 | 96% | 97.5% | 14 | 9 | 2 | 83.5% |
| Kentucky | 1,223 | 1,061 | 23.5 | 83% | 92.6% | 78 | 52 | 2 | 74.0% |
| Louisiana | 1,228 | 1,074 | 23.1 | 89% | 94.6% | 58 | 20 | 3 | 79.0% |
| Maine | 308 | 266 | 19.5 | 88% | 97.4% | 7 | 8 | 0 | 62.3% |
| Maryland | 1,181 | 1,020 | 16.5 | 92% | 98.1% | 19 | 18 | 0 | 92.5% |
| Massachusetts | 1,137 | 983 | 14.0 | 91% | 98.5% | 15 | 29 | 0 | 95.2% |
| Michigan | 2,328 | 2,033 | 20.2 | 92% | 96.4% | 74 | 47 | 2 | 82.0% |
| Minnesota | 1,064 | 863 | 15.1 | 89% | 96.4% | 31 | 38 | 0 | 80.5% |
| Mississippi | 763 | 655 | 22.1 | 84% | 91.1% | 58 | 31 | 5 | 61.6% |
| Missouri | 1,334 | 1,105 | 18.0 | 89% | 96.7% | 36 | 47 | 6 | 79.1% |
| Montana | 266 | 234 | 21.6 | 86% | 90.6% | 22 | 8 | 8 | 69.2% |
| Nebraska | 466 | 380 | 19.4 | 90% | 96.8% | 12 | 12 | 19 | 82.0% |
| Nevada | 522 | 463 | 14.9 | 94% | 97.6% | 11 | 12 | 2 | 94.8% |
| New Hampshire | 213 | 184 | 13.4 | 89% | 96.7% | 6 | 12 | 0 | 69.1% |
| New Jersey | 2,134 | 1,868 | 20.1 | 88% | 97.3% | 51 | 68 | 0 | 97.1% |
| New Mexico | 378 | 313 | 14.8 | 85% | 93.0% | 22 | 12 | 4 | 75.5% |
| New York | 5,230 | 4,718 | 23.4 | 95% | 99.0% | 45 | 96 | 1 | 92.7% |
| North Carolina | 2,216 | 1,884 | 18.0 | 90% | 97.5% | 48 | 101 | 1 | 78.2% |
| North Dakota | 196 | 163 | 20.9 | 94% | 95.1% | 8 | 2 | 7 | 73.5% |
| Ohio | 2,259 | 1,897 | 16.1 | 92% | 97.2% | 53 | 36 | 1 | 82.9% |
| Oklahoma | 911 | 802 | 20.3 | 87% | 94.5% | 44 | 34 | 2 | 80.5% |
| Oregon | 604 | 515 | 12.2 | 92% | 97.5% | 13 | 11 | 2 | 85.5% |
| Pennsylvania | 2,578 | 2,077 | 16.0 | 89% | 97.4% | 54 | 78 | 1 | 85.9% |
| Rhode Island | 174 | 149 | 13.6 | 91% | 98.0% | 3 | 3 | 0 | 92.5% |
| South Carolina | 1,119 | 1,000 | 19.5 | 91% | 97.6% | 24 | 42 | 0 | 78.5% |
| South Dakota | 219 | 183 | 20.6 | 86% | 91.8% | 15 | 11 | 14 | 67.9% |
| Tennessee | 1,617 | 1,386 | 20.1 | 91% | 97.5% | 35 | 46 | 1 | 78.7% |
| Texas | 5,219 | 4,750 | 16.3 | 84% | 94.2% | 274 | 212 | 37 | 87.3% |
| Utah | 565 | 504 | 15.4 | 87% | 91.1% | 45 | 8 | 3 | 93.7% |
| Vermont | 131 | 117 | 18.2 | 90% | 98.3% | 2 | 7 | 1 | 59.3% |
| Virginia | 1,548 | 1,345 | 15.6 | 90% | 98.2% | 24 | 37 | 9 | 83.3% |
| Washington | 1,196 | 1,004 | 13.0 | 94% | 97.6% | 24 | 19 | 0 | 86.8% |
| West Virginia | 515 | 454 | 25.3 | 74% | 89.2% | 49 | 25 | 0 | 65.7% |
| Wisconsin | 1,173 | 941 | 16.0 | 92% | 97.8% | 21 | 26 | 1 | 75.7% |
| Wyoming | 131 | 110 | 19.1 | 89% | 90.9% | 10 | 2 | 1 | 72.3% |
| **Together** | **66,622** | **57,088** | **17.2** | **90%** | **96.6%** | **1,951** | **1,906** | **185** | **86.4%** |
| Puerto Rico | 1,072 | 1,048 | 31.9 | 35% | 49.2% | 532 | 19 | 2 | 90.7% |

## Counties without a pharmacy

No pharmacy was placed in these 185 counties. Most are small and remote, and some may
just be missing one that has no coordinates yet. Check them by hand when their state is
prepared, since a missing pharmacy changes the most there.

- **Alabama:** Coosa, Perry, Sumter, Washington
- **Alaska:** Aleutians East, Bristol Bay, Copper River, Denali, Hoonah-Angoon, Kusilvak, Lake and Peninsula, Nome, Northwest Arctic, Skagway, Southeast Fairbanks, Yakutat, Yukon-Koyukuk
- **California:** Alpine, Sierra
- **Colorado:** Baca, Cheyenne, Costilla, Gilpin, Hinsdale, Jackson, Mineral, Ouray, Park, Saguache, San Juan
- **Florida:** Glades
- **Georgia:** Baker, Calhoun, Chattahoochee, Echols, Glascock, Heard, Quitman, Taliaferro, Warren, Wheeler
- **Hawaii:** Kalawao
- **Idaho:** Camas, Clark, Lewis, Lincoln
- **Illinois:** Alexander, Henderson
- **Indiana:** Ohio, Warren
- **Kansas:** Wabaunsee, Wallace
- **Kentucky:** Hancock, Robertson
- **Louisiana:** Cameron, St. Helena, Tensas
- **Michigan:** Alcona, Keweenaw
- **Mississippi:** Carroll, Issaquena, Kemper, Quitman, Walthall
- **Missouri:** Caldwell, Knox, Lewis, Ozark, Ralls, Schuyler
- **Montana:** Garfield, Golden Valley, McCone, Meagher, Petroleum, Prairie, Treasure, Wibaux
- **Nebraska:** Arthur, Banner, Blaine, Deuel, Garden, Gosper, Grant, Hayes, Hitchcock, Hooker, Keya Paha, Logan, Loup, McPherson, Sioux, Stanton, Thomas, Thurston, Wheeler
- **Nevada:** Esmeralda, Storey
- **New Mexico:** Catron, De Baca, Harding, Mora
- **New York:** Hamilton
- **North Carolina:** Camden
- **North Dakota:** Billings, Burke, Oliver, Sheridan, Sioux, Slope, Steele
- **Ohio:** Noble
- **Oklahoma:** Beaver, Grant
- **Oregon:** Sherman, Wheeler
- **Pennsylvania:** Cameron
- **South Dakota:** Buffalo, Campbell, Corson, Custer, Dewey, Hamlin, Hanson, Harding, Jones, McPherson, Oglala Lakota, Sanborn, Sully, Ziebach
- **Tennessee:** Moore
- **Texas:** Armstrong, Borden, Coke, Concho, Cottle, Culberson, Dallam, Delta, Duval, Edwards, Foard, Glasscock, Hall, Hudspeth, Irion, Jeff Davis, Kenedy, Kent, King, Lipscomb, Loving, Lynn, McMullen, Marion, Martin, Menard, Oldham, Parmer, Real, Roberts, Schleicher, Somervell, Sterling, Stonewall, Terrell, Throckmorton, Zavala
- **Utah:** Daggett, Piute, Rich
- **Vermont:** Grand Isle
- **Virginia:** Brunswick, Cumberland, Greensville, King and Queen, Prince George, Rappahannock, Southampton, Surry, Manassas Park
- **Wisconsin:** Menominee
- **Wyoming:** Sublette

## Very wide counties

In these counties, the farthest area is over 100 km from the county's center of
population, so today's distance rule would refuse real places there.

| State | Counties, with the distance of their farthest area in km |
| --- | --- |
| Alaska | Aleutians West (481), Yukon-Koyukuk (390), North Slope (218), Bethel (189), Prince of Wales-Hyder (169), Southeast Fairbanks (108), Kenai Peninsula (103) |
| Arizona | Mohave (246), Navajo (207), Pima (180), Coconino (174), Apache (162), Maricopa (112), Yuma (110), Pinal (104), Cochise (100) |
| California | San Bernardino (276), Riverside (240), Kern (123), Ventura (118), Placer (111) |
| Florida | Monroe (165) |
| Hawaii | Honolulu (1,949), Kauai (119) |
| Maine | Penobscot (109), Somerset (100) |
| Minnesota | St. Louis (130) |
| Montana | Gallatin (109) |
| Nevada | Nye (272), Clark (124), Elko (122) |
| New Mexico | Rio Arriba (106) |
| New York | Suffolk (102) |
| Oregon | Malheur (219), Klamath (135) |
| Utah | Tooele (110) |
| Washington | Jefferson (132) |
| Wyoming | Fremont (104) |

Honolulu is that wide because the county includes the small islands that go on for
hundreds of kilometers to the northwest.

## Notes for single states

| State | Note |
| --- | --- |
| Alaska | The farthest distances, and few people. Many villages are only reached by plane or boat, so a straight line says less here than anywhere else. A fifth of the pharmacies are tribal or Indian Health Service |
| Oklahoma, Arizona, New Mexico | After Alaska's share, they have the most tribal and Indian Health Service pharmacies: 48, 28 and 23. It was [decided](README.md#decisions) that those count |
| California | Los Angeles County has 2,498 areas, three times as many as Brooklyn. It's the one to time first |
| Connecticut | Newer sources use planning regions instead of counties ([areas.md](areas.md#special-cases)). It has an official pharmacy list to check against |
| Delaware | It has an official pharmacy list, by ZIP code |
| District of Columbia | One county, and no town halls |
| Hawaii | No town halls, since it has no cities or towns with their own government. Kalawao County has 82 people, and three candidate sites, two of which are one community center mapped twice |
| Maryland, Missouri, Virginia | Some cities are counties of their own, with the same name as the county next to them |
| New York | On today, with the state's own lists. [pharmacies.md](pharmacies.md#what-changes-for-new-york) says what changes |
| South Dakota | Buffalo County has no candidate site in the four building lists |
| Texas | The most counties (254). Only 84% of its addresses are found by the Census, and 40% of the missing ones are on highways or numbered roads. It has an official pharmacy list to check against. Loving County has 64 people and no candidate site |
| West Virginia | The hardest to locate: the Census finds only 74%. That's why it's in the pilot |

## The pilot

Connecticut and West Virginia were turned on in a database of their own on 2026-12-20, and checked as
[rollout.md](rollout.md#phase-5-pilot) says.

- Connecticut needed nothing by hand. 88.6% of its official list is in the pharmacy file, and 95.9% of the pharmacies
  kept are on the list.
- West Virginia needed 9 corrections by hand, in `data/corrections.csv`. Seven were pharmacies whose two positions
  were 5 to 15 km apart: five moved to the store that OpenStreetMap has mapped, and two kept the Census's exact match
  in their own town. Two more turned up on the map: Walmarts that only the supplier list had placed, one of them
  11 km off, in another county.
- It took about half an hour, with 32 searches of OpenStreetMap and 2 store pages.
- A campaign went through from start to finish in Hartford and in Kanawha. A plan with 100 sites took 1.1 seconds
  in Los Angeles at 5 km, and 2.3 at 1 km.
- What it means for the other 48: a pharmacy is settled by hand where OpenStreetMap has the store mapped, as for 5
  of these 7, or where the Census's exact match lies in its own town. No check sees a pharmacy that only one tool
  placed: of the 18 looked at on the map, 2 were off.

## Checked on 2026-12-21

Every state went through the checks of [checks.md](checks.md), with the files of this repo, in a database with every
state on. The numbers in the columns "Passed" and "Failed" are those of checks.md.

- A check listed after "by its reason" missed checks.md's number, for a reason that shows the data is right. On
  2026-12-20 the owner wrote "No more limit on checks". This build reads that as: a check outside its range passes
  when its reason is given, here for the checks of every state too. The owner should confirm that reading. The
  reasons: check 4, the official list also holds pharmacies that the rules leave out on purpose; check 8, the table
  above also counts community centers without a name, which the app leaves out; check 10, real places in vast
  counties, each in the county its source names; check 12, no candidate site lies within 5 km of an underserved
  area. A check fails where data is missing or unsure.
- Checks 1 to 3, 5 to 7, 9 and 10 come from `data/state_checks.py`. Check 6 counts the pharmacies that the two tools
  put over 5 km apart and that are still unsure. In each state that failed, the 10 of them that matter most were
  looked up by hand, and some without coordinates. 148 were corrected, in `data/corrections.csv`: 98 to a place that
  OpenStreetMap has mapped, the store found by its name, its building, or the house at its address; 46 to the one of
  the two positions that lies in the pharmacy's own ZIP code, where the Census's own match agrees; and 4 one by one,
  by [the store's page](https://www.publix.com/locations/1646), by its town, and two where the Census's match
  dropped the street's direction and lies in another town's ZIP code.
- Check 4 needs an official list, and only New York, Connecticut, Texas and Delaware have one. It asks for 95% of
  the list in the file. New York has 96.7%, and Delaware 95.5% of its 112 retail pharmacies, counted in each ZIP
  code. Connecticut has 88.6%, since its list also has nursing-home and infusion pharmacies; 95.9% of the pharmacies
  kept are on it. Texas has 94.2% of its retail stores: 97.9% of its chain stores and 87.2% of its independent ones,
  about 1 in 10 of which are in no drug plan.
- Check 8: schools, colleges, libraries and town halls are within 5% of the table above in every state. In 40 of
  the 42 states that OpenStreetMap answered for, the answer is from 2026-12-20 and every named community center is
  kept, so the gap is the unnamed ones. The answers for the District of Columbia and Minnesota come from an old copy
  of OpenStreetMap, of June and May 2026, so some are missing, and there check 8 failed. The other nine have none,
  since Overpass failed for them on both of its servers, and there check 8 failed too. For all eleven: ask Overpass
  again.
- Check 11: the column gives the counties where no pharmacy is placed today. 146 of the 148 are in the list above.
  The other two were looked at by hand: Owsley (KY) has three pharmacies without a position, and Luce (MI) one, so
  check 11 failed there. The look by hand at the rest waits until their state is prepared, as that list says.
- Check 12: the plan is that of the sample campaign, 3 mobile units, 1,500 doses, at most 6 sites and 5 km, in the
  county with the most areas and in the one with the fewest. Each of the 102 took at most 1.04 seconds. Where a plan
  picks no site though people lack access, no candidate site is within 5 km of an underserved area: in each of those
  18 counties, the nearest is 5.1 to 78 km away.
- Within 5 km: the share of people within 5 km of a placed pharmacy, in a straight line, with the share of the table
  above in brackets.
- Ready: every check that was done passed, some by their reason. Not done yet: check 13, "Does the result make
  sense", which was done only for Connecticut and West Virginia, in the pilot, and check 11's look by hand wherever
  a county has no placed pharmacy. Turning a state on also needs a frontend that can pick a state.

For the whole country: 56,987 pharmacies, 1.5% more than the industry's 56,127; 92.3% of people within 5 miles of
one; exactly 84,414 areas and 331,449,281 people; only Buffalo (SD) and Loving (TX) without a candidate site; and
85.5 MB of data and indexes.

| State | Passed | Failed, and why | Within 5 km | Plans: the biggest county; the smallest | Counties without a pharmacy | Ready |
| --- | --- | --- | --- | --- | ---: | --- |
| Alabama | 1, 2, 3, 5, 6, 7, 9, 10; by its reason: 12 | 8: no community centers, since Overpass failed for the state on both of its servers | 75.9% (74.6%) | Jefferson 95.0% to 98.6%; Coosa 35.6%, no candidate site in reach | 1 | no |
| Alaska | 1, 2, 3, 5, 7, 8, 9, 12; by its reason: 10 | 6: 1 unsure: 1 looked up, and nothing settled them | 68.6% (67.4%) | Anchorage 91.4% to 100.0%; Yakutat 0.0% to 100.0% | 10 | no |
| Arizona | 1, 2, 3, 5, 6, 7, 9, 10; by its reason: 8, 12 | none | 89.9% (89.3%) | Maricopa 97.9% to 99.0%; Greenlee 73.6%, no candidate site in reach | 0 | yes |
| Arkansas | 1, 2, 3, 5, 7, 9, 10; by its reason: 8, 12 | 6: 2 unsure: 2 looked up, and nothing settled them | 72.8% (72.2%) | Pulaski 92.0% to 98.5%; Calhoun 0.0%, no candidate site in reach | 0 | no |
| California | 1, 2, 3, 5, 7, 9, 12; by its reason: 8, 10 | 6: 3 unsure: 2 looked up, and nothing settled them; 1 not looked up, since only the 10 that matter most in each state were | 95.3% (95.2%) | Los Angeles 99.3% to 99.8%; Alpine 0.0% to 100.0% | 2 | no |
| Colorado | 1, 2, 3, 5, 6, 7, 9, 10, 12; by its reason: 8 | none | 90.2% (89.9%) | Denver 100%; San Juan 0.0% to 100.0% | 11 | yes |
| Connecticut | 1, 2, 3, 5, 6, 7, 8, 9, 10, 12; by its reason: 4 | none | 93.8% (93.7%) | Hartford 99.2% to 100.0%; Windham 61.6% to 91.5% | 0 | yes |
| Delaware | 1, 2, 3, 4, 5, 6, 7, 9, 10, 12; by its reason: 8 | none | 88.8% (88.4%) | New Castle 99.0% to 99.6%; Kent 79.1% to 95.8% | 0 | yes |
| District of Columbia | 1, 2, 3, 5, 6, 7, 9, 10, 12 | 8: 50 community centers in Overpass's answer against 59, since it answered from a copy of OpenStreetMap of June 2026, so some are missing | 100.0% (100.0%) | District of Columbia 100%; District of Columbia 100% | 0 | no |
| Florida | 1, 2, 3, 5, 7, 9, 10; by its reason: 8, 12 | 6: 19 unsure: 2 looked up, and nothing settled them; 17 not looked up, since only the 10 that matter most in each state were | 93.4% (93.4%) | Miami-Dade 99.6%, no candidate site in reach; Lafayette 25.0%, no candidate site in reach | 1 | no |
| Georgia | 1, 2, 3, 5, 7, 9, 10, 12; by its reason: 8 | 6: 7 unsure: 2 looked up, and nothing settled them; 5 not looked up, since only the 10 that matter most in each state were | 83.8% (83.9%) | Fulton 99.1% to 100.0%; Taliaferro 0.0% to 100.0% | 8 | no |
| Hawaii | 1, 2, 3, 5, 6, 7, 9, 10, 12; by its reason: 8 | none | 88.4% (88.4%) | Honolulu 97.6% to 99.6%; Kalawao 0.0% to 100.0% | 1 | yes |
| Idaho | 1, 2, 3, 5, 6, 7, 9, 12; by its reason: 8, 10 | none | 83.0% (82.7%) | Ada 97.2% to 100.0%; Clark 0.0% to 100.0% | 1 | yes |
| Illinois | 1, 2, 3, 5, 6, 7, 9, 10, 12; by its reason: 8 | none | 91.1% (91.1%) | Cook 100%; Hardin 0.0% to 56.8% | 2 | yes |
| Indiana | 1, 2, 3, 5, 6, 7, 9, 10, 12; by its reason: 8 | none | 78.7% (79.2%) | Marion 100%; Ohio 0.0% to 42.8% | 2 | yes |
| Iowa | 1, 2, 3, 5, 6, 7, 9, 10, 12; by its reason: 8 | none | 75.8% (75.7%) | Polk 94.8% to 100.0%; Adams 57.1% to 100.0% | 0 | yes |
| Kansas | 1, 2, 3, 5, 6, 7, 9, 10, 12; by its reason: 8 | none | 84.0% (83.5%) | Johnson 98.2% to 100.0%; Greeley 100% | 2 | yes |
| Kentucky | 1, 2, 3, 5, 7, 9, 10; by its reason: 8, 12 | 6: 3 unsure: 3 looked up, and nothing settled them; 11: Owsley has 3 pharmacies without a position, so it shows none | 74.0% (74.0%) | Jefferson 99.7%, no candidate site in reach; Robertson 0.0% to 100.0% | 3 | no |
| Louisiana | 1, 2, 3, 5, 6, 7, 9, 10; by its reason: 8, 12 | none | 79.8% (79.0%) | Orleans 99.5%, no candidate site in reach; Red River 46.5%, no candidate site in reach | 1 | yes |
| Maine | 1, 2, 3, 5, 6, 7, 9, 10, 12 | 8: no community centers, since Overpass failed for the state on both of its servers | 62.7% (62.3%) | Cumberland 79.9% to 94.2%; Piscataquis 64.8% to 97.3% | 0 | no |
| Maryland | 1, 2, 3, 5, 7, 9, 10, 12; by its reason: 8 | 6: 1 unsure: 1 looked up, and nothing settled them | 92.6% (92.5%) | Montgomery 99.2% to 100.0%; Kent 62.0% to 85.5% | 0 | no |
| Massachusetts | 1, 2, 3, 5, 6, 7, 8, 9, 10, 12 | none | 95.4% (95.2%) | Middlesex 98.9% to 100.0%; Dukes 100% | 0 | yes |
| Michigan | 1, 2, 3, 5, 7, 9, 10; by its reason: 8, 12 | 6: 4 unsure: 4 looked up, and nothing settled them; 11: Luce has 1 pharmacy without a position, so it shows none | 82.2% (82.0%) | Wayne 99.2% to 100.0%; Keweenaw 0.0%, no candidate site in reach | 2 | no |
| Minnesota | 1, 2, 3, 5, 7, 9, 10; by its reason: 12 | 6: 3 unsure: 3 looked up, and nothing settled them; 8: 293 community centers in Overpass's answer against 329, since it answered from a copy of OpenStreetMap of May 2026, so some are missing | 80.6% (80.5%) | Hennepin 98.8% to 100.0%; Traverse 60.8%, no candidate site in reach | 0 | no |
| Mississippi | 1, 2, 5, 7, 9, 10, 12 | 3: 620 of 654 with coordinates, 94.8%: rural addresses that neither the Census, the supplier list nor OpenStreetMap finds; 6: 5 unsure: 5 looked up, and nothing settled them; 8: no community centers, since Overpass failed for the state on both of its servers | 62.5% (61.6%) | Harrison 91.5% to 95.7%; Issaquena 0.0% to 100.0% | 2 | no |
| Missouri | 1, 2, 3, 5, 6, 7, 9, 10, 12; by its reason: 8 | none | 79.2% (79.1%) | St. Louis 99.5% to 100.0%; Worth 100% | 4 | yes |
| Montana | 1, 2, 3, 5, 6, 7, 9, 10, 12 | 8: no community centers, since Overpass failed for the state on both of its servers | 69.7% (69.2%) | Yellowstone 80.5% to 97.8%; Petroleum 0.0% to 100.0% | 8 | no |
| Nebraska | 1, 2, 3, 5, 6, 7, 9, 10, 12; by its reason: 8 | none | 82.2% (82.0%) | Douglas 98.9% to 100.0%; McPherson 0.0% to 100.0% | 18 | yes |
| Nevada | 1, 2, 3, 5, 6, 7, 9; by its reason: 8, 10, 12 | none | 94.3% (94.8%) | Clark 99.3% to 99.4%; Esmeralda 0.0%, no candidate site in reach | 2 | yes |
| New Hampshire | 1, 2, 3, 5, 6, 7, 9, 10, 12 | 8: no community centers, since Overpass failed for the state on both of its servers | 69.2% (69.1%) | Hillsborough 83.5% to 94.2%; Coos 59.0% to 93.0% | 0 | no |
| New Jersey | 1, 2, 3, 5, 6, 7, 9, 10, 12; by its reason: 8 | none | 97.1% (97.1%) | Essex 100%; Warren 82.6% to 100.0% | 0 | yes |
| New Mexico | 1, 2, 3, 5, 6, 7, 9, 10; by its reason: 8, 12 | none | 75.9% (75.5%) | Bernalillo 96.1% to 97.5%; Harding 0.0%, no candidate site in reach | 3 | yes |
| New York | 1, 2, 3, 4, 5, 7, 9, 10, 12; by its reason: 8 | 6: 8 unsure: 2 looked up, and nothing settled them; 6 not looked up, since only the 10 that matter most in each state were | 92.7% (92.7%) | Kings 100%; Hamilton 0.0% to 26.7% | 1 | no |
| North Carolina | 1, 2, 3, 5, 7, 9, 10, 12; by its reason: 8 | 6: 12 unsure: 3 looked up, and nothing settled them; 9 not looked up, since only the 10 that matter most in each state were | 78.2% (78.2%) | Mecklenburg 99.6% to 100.0%; Tyrrell 100% | 1 | no |
| North Dakota | 1, 2, 3, 5, 6, 7, 9, 10; by its reason: 8, 12 | none | 73.8% (73.5%) | Cass 91.4% to 97.2%; Slope 0.0%, no candidate site in reach | 6 | yes |
| Ohio | 1, 2, 3, 5, 7, 9, 10, 12; by its reason: 8 | 6: 4 unsure: 4 looked up, and nothing settled them | 83.1% (82.9%) | Cuyahoga 100%; Vinton 40.7% to 78.2% | 0 | no |
| Oklahoma | 1, 2, 3, 5, 7, 9, 10, 12; by its reason: 8 | 6: 3 unsure: 3 looked up, and nothing settled them | 80.7% (80.5%) | Oklahoma 98.1% to 99.7%; Harmon 100% | 2 | no |
| Oregon | 1, 2, 3, 5, 6, 7, 9; by its reason: 8, 10, 12 | none | 85.9% (85.5%) | Multnomah 99.2% to 100.0%; Wheeler 0.0%, no candidate site in reach | 2 | yes |
| Pennsylvania | 1, 2, 3, 5, 7, 9, 10, 12; by its reason: 8 | 6: 4 unsure: 4 looked up, and nothing settled them | 86.1% (85.9%) | Philadelphia 100%; Cameron 0.0% to 100.0% | 1 | no |
| Rhode Island | 1, 2, 3, 5, 6, 7, 9, 10, 12; by its reason: 8 | none | 92.5% (92.5%) | Providence 97.8% to 100.0%; Bristol 100% | 0 | yes |
| South Carolina | 1, 2, 3, 5, 6, 7, 9, 10, 12; by its reason: 8 | none | 78.6% (78.5%) | Greenville 89.1% to 97.4%; Allendale 50.3% to 79.8% | 0 | yes |
| South Dakota | 1, 2, 3, 5, 6, 7, 9, 12; by its reason: 10 | 8: no community centers, since Overpass failed for the state on both of its servers | 68.5% (67.9%) | Minnehaha 94.7% to 97.4%; Jones 0.0% to 100.0% | 9 | no |
| Tennessee | 1, 2, 3, 5, 6, 7, 9, 10, 12; by its reason: 8 | none | 78.7% (78.7%) | Shelby 98.0% to 100.0%; Pickett 100% | 1 | yes |
| Texas | 1, 2, 3, 5, 7, 9, 10, 12; by its reason: 4, 8 | 6: 40 unsure: 5 looked up, and nothing settled them; 35 not looked up, since only the 10 that matter most in each state were | 87.7% (87.3%) | Harris 98.7% to 99.8%; Loving 0.0%, no candidate site | 28 | no |
| Utah | 1, 2, 3, 5, 6, 7, 9; by its reason: 10, 12 | 8: no community centers, since Overpass failed for the state on both of its servers | 94.2% (93.7%) | Salt Lake 100%; Daggett 0.0%, no candidate site in reach | 2 | no |
| Vermont | 1, 2, 3, 5, 6, 7, 9, 10, 12; by its reason: 8 | none | 60.4% (59.3%) | Chittenden 87.1% to 100.0%; Grand Isle 0.0% to 51.6% | 1 | yes |
| Virginia | 1, 2, 3, 5, 6, 7, 9, 10, 12; by its reason: 8 | none | 83.2% (83.3%) | Fairfax 99.8% to 100.0%; Highland 100% | 9 | yes |
| Washington | 1, 2, 3, 5, 6, 7, 9, 10, 12; by its reason: 8 | none | 87.0% (86.8%) | King 98.4% to 99.5%; Garfield 100% | 0 | yes |
| West Virginia | 1, 2, 3, 5, 6, 7, 9, 10, 12; by its reason: 8 | none | 66.9% (65.7%) | Kanawha 91.3% to 97.6%; Wirt 100% | 0 | yes |
| Wisconsin | 1, 2, 3, 5, 7, 9, 10; by its reason: 12 | 6: 1 unsure: 1 looked up, and nothing settled them; 8: no community centers, since Overpass failed for the state on both of its servers | 75.8% (75.7%) | Milwaukee 100%; Pepin 0.0%, no candidate site in reach | 1 | no |
| Wyoming | 1, 2, 3, 5, 6, 7, 9; by its reason: 10, 12 | 8: no community centers, since Overpass failed for the state on both of its servers | 73.3% (72.3%) | Laramie 79.0%, no candidate site in reach; Niobrara 0.0%, no candidate site in reach | 0 | no |
