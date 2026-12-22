# db.sh: this run's own MongoDB. Start it in the background. It runs until stop.sh, and its files stay for the next turn
source "$(dirname "${BASH_SOURCE[0]}")/w.sh"
mkdir -p "$W/db"
if ss -ltnH "sport = :$DB_PORT" | grep -q .; then echo "port $DB_PORT is in use already"; exit 1; fi
exec "$HOME/.local/bin/mongod" --dbpath "$W/db" --port "$DB_PORT" --bind_ip 127.0.0.1 --logpath "$W/mongod.log" --logappend
