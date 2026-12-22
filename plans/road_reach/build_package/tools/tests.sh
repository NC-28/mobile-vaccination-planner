# tests.sh: the API's tests in this run's own database, where they use seDB_test. All of them take about 5 minutes.
# With folders, only theirs: bash tmp/tools/tests.sh access roads
source "$(dirname "${BASH_SOURCE[0]}")/settings.sh"
start=$(date +%s)
if [ $# -eq 0 ]; then
  make all_tests CLOUD_MONGO=1 > "$W/tests.log" 2>&1; code=$?
else
  code=0
  : > "$W/tests.log"
  for folder in "$@"; do make -C "$folder" tests CLOUD_MONGO=1 >> "$W/tests.log" 2>&1 || code=1; done
fi
grep -E "^(FAILED|ERROR)|^[^ ]+\.py:[0-9]+:[0-9]+: [A-Z][0-9]+|[0-9]+ (passed|failed|skipped)" "$W/tests.log" | tail -40
grep -oE "[0-9]+ passed" "$W/tests.log" | awk '{n += $1} END {print n " passed in all"}'
echo "tests: exit $code after $(( $(date +%s) - start )) seconds. The whole log: $W/tests.log"
exit $code
