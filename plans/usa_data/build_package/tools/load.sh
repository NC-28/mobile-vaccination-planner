# load.sh: make load_data into this run's own database, after checking that it's that one
source "$(dirname "${BASH_SOURCE[0]}")/settings.sh"
python -c "
import os, data.db_connect as dbc
address = dbc.connect_db().address
assert address == ('127.0.0.1', int(os.environ['DB_PORT'])), address
print('the database of this run:', address)" > "$W/address.txt" 2>&1 || { cat "$W/address.txt"; exit 1; }
tail -1 "$W/address.txt"
start=$(date +%s)
make load_data CLOUD_MONGO=1; code=$?
echo "make load_data: exit $code after $(( $(date +%s) - start )) seconds"
exit $code
