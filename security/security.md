# Requirements for Security System

## Features Needed

- Different users have different permissions: each person can only change what they added.
- Do we need group permissions? Not now. There are no teams, no sharing and no admin.
- We should be fine-grained about access... everyone sees a loaded site, for example, but nobody can update or delete it.
- We must be able to easily add different types of security checks as required, e.g.,
    - login
    - owner
    - auth key
    - dual factor
    - biometrics
    - IP address
- If there is no security record for some feature or action, asking about it is an error, so a typo can't open anything.

## Design

- There is a record for each kind of item that people add: both kinds of sites, campaigns and mobile units. The table under "Permissions" in [ARCHITECTURE.md](../ARCHITECTURE.md) says what they come to, and the tests compare the two.
- An item has an owner, the person who added it, instead of a record having a list of users. A list would have to grow with every account, and couldn't say "your own".
- What `make load_data` loads has no owner. Everyone sees it, and nobody can change it in the app.
- The records are in the code, not in our DB. They change only when the code does, the tests check them, and an empty or half-loaded collection can't change who may do what.
- We use CRUD. Working with a campaign's results, scenarios and routes counts as reading or updating the campaign.
- Having a dictionary of bools to specify checks needed will permit easily adding more later.
