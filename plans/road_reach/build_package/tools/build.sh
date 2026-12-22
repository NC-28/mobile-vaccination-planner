# build.sh: the build step of the road km, with this run's settings, cache and region: bash tmp/tools/build.sh NY
# Start it with run_in_background. Its output goes to W/build.log, and its last lines say how it ended
source "$(dirname "${BASH_SOURCE[0]}")/settings.sh"
[ -x "$W/engine/bin/python" ] || { echo "no engine yet: run engine.sh"; exit 1; }
[ -f "$W/cache/us-northeast.osm.pbf" ] || { echo "no region yet: run get.sh"; exit 1; }
start=$(date +%s)
"$W/engine/bin/python" -m roads.build --cache "$W/cache" --region "$W/cache/us-northeast.osm.pbf" "$@" > "$W/build.log" 2>&1
code=$?
tail -40 "$W/build.log"
echo "build: exit $code after $(( $(date +%s) - start )) seconds. The whole log: $W/build.log"
exit $code
