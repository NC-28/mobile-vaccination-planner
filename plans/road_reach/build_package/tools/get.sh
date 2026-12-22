# get.sh: downloads Geofabrik's region into W/cache/us-northeast.osm.pbf, going on where it stopped, for at most 9
# minutes, then checks its .md5. Give it the address with the date in its name, which -latest leads to:
# bash tmp/tools/get.sh https://download.geofabrik.de/north-america/us-northeast/us-northeast-<date>.osm.pbf
# Run it again while it exits with 3
source "$(dirname "${BASH_SOURCE[0]}")/w.sh"
address=${1:?the address with the date in its name}
file="$W/cache/us-northeast.osm.pbf"
mkdir -p "$W/cache"
timeout 540 curl -sS -L -C - -o "$file" "$address"
size=$(curl -sIL "$address" | tr -d '\r' | awk -F': ' 'tolower($1) == "content-length" {n = $2} END {print n}')
have=$(stat -c %s "$file")
echo "$have of $size bytes"
if [ "$have" != "$size" ]; then echo "not done yet: run it again"; exit 3; fi
want=$(curl -sL "$address.md5" | cut -d' ' -f1)
got=$(md5sum "$file" | cut -d' ' -f1)
if [ "$want" = "$got" ]; then echo "done: its md5 $got matches"; else echo "its md5 $got isn't $want"; exit 1; fi
