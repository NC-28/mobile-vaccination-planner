# Installing MongoDB on WSL

How to install MongoDB Community Edition 8.0 on Ubuntu, in WSL or not. If
something goes wrong, see
[MongoDB's own guide](https://www.mongodb.com/docs/manual/tutorial/install-mongodb-on-ubuntu/).

1. Check which Ubuntu you have:

   ```bash
   cat /etc/lsb-release
   ```

   ```text
   DISTRIB_ID=Ubuntu
   DISTRIB_RELEASE=22.04
   DISTRIB_CODENAME=jammy
   DISTRIB_DESCRIPTION="Ubuntu 22.04.3 LTS"
   ```

   MongoDB 8.0 needs a 64-bit 24.04 (`noble`), 22.04 (`jammy`) or 20.04
   (`focal`).

2. Install the two tools that the next step uses:

   ```bash
   sudo apt update
   sudo apt-get install gnupg curl
   ```

   If you have them already, it says so:

   ```text
   curl is already the newest version (7.81.0-1ubuntu1.18).
   gnupg is already the newest version (2.2.27-3ubuntu2.1).
   ```

3. Import the key that MongoDB's packages are signed with:

   ```bash
   curl -fsSL https://www.mongodb.org/static/pgp/server-8.0.asc | \
     sudo gpg -o /usr/share/keyrings/mongodb-server-8.0.gpg --dearmor
   ```

4. Add MongoDB's packages to the ones Ubuntu can install. In this command,
   `jammy` is the codename from step 1, so change it if yours is another:

   ```bash
   echo "deb [ arch=amd64,arm64 signed-by=/usr/share/keyrings/mongodb-server-8.0.gpg ] https://repo.mongodb.org/apt/ubuntu jammy/mongodb-org/8.0 multiverse" | \
     sudo tee /etc/apt/sources.list.d/mongodb-org-8.0.list
   ```

5. Install it:

   ```bash
   sudo apt update
   sudo apt-get install -y mongodb-org
   ```

6. Start it, and open its shell to see that it answers. `exit` leaves the shell:

   ```bash
   sudo systemctl start mongod
   mongosh
   ```

To stop MongoDB again, run `sudo systemctl stop mongod`.
