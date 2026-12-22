# api.sh: the API on port 8138 with this run's database and the Google key, for S7's look at the pages. Start it with
# run_in_background, and stop it by its process ID before the turn's report
source "$(dirname "${BASH_SOURCE[0]}")/settings.sh"
source "$(dirname "${BASH_SOURCE[0]}")/google.sh"
if ss -ltnH "sport = :8138" | grep -q .; then echo "port 8138 is in use already"; exit 1; fi
exec flask --app server.endpoints run --host 127.0.0.1 --port 8138
