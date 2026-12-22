# up.sh: waits until this run's MongoDB takes connections, and checks that the one listening keeps its files in W
source "$(dirname "${BASH_SOURCE[0]}")/w.sh"
for i in $(seq 60); do
  if ss -ltnH "sport = :$DB_PORT" | grep -q .; then
    listener=$(ss -ltnpH "sport = :$DB_PORT" | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2)
    lock=$(tr -d '[:space:]' < "$W/db/mongod.lock" 2>/dev/null)
    if [ -n "$listener" ] && [ "$listener" = "$lock" ]; then
      echo "port $DB_PORT listens: this run's mongod, pid $listener"; exit 0
    fi
    echo "port $DB_PORT listens, but not the mongod of $W: pid ${listener:-unknown}, lock ${lock:-empty}"; exit 1
  fi
  sleep 1
done
echo "port $DB_PORT doesn't listen. The end of $W/mongod.log:"; tail -5 "$W/mongod.log"; exit 1
