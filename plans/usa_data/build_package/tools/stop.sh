# stop.sh: shuts down this run's MongoDB. Its files stay, for the next turn
source "$(dirname "${BASH_SOURCE[0]}")/w.sh"
if ss -ltnH "sport = :$DB_PORT" | grep -q .; then
  "$HOME/.local/bin/mongod" --shutdown --dbpath "$W/db" > /dev/null 2>&1 || echo "mongod --shutdown failed"
fi
sleep 1
if ss -ltnH "sport = :$DB_PORT" | grep -q .; then echo "port $DB_PORT is still in use"; else echo "port $DB_PORT is free"; fi
