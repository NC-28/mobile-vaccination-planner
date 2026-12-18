# up.sh: waits until this run's MongoDB takes connections
source "$(dirname "${BASH_SOURCE[0]}")/w.sh"
for i in $(seq 60); do
  ss -ltnH "sport = :$DB_PORT" | grep -q . && { echo "port $DB_PORT listens"; exit 0; }
  sleep 1
done
echo "port $DB_PORT doesn't listen. The end of $W/mongod.log:"; tail -5 "$W/mongod.log"; exit 1
