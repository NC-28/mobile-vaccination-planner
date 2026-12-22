# road_py.sh: the engine's own Python, from engine.sh, with this run's settings, such as:
# bash tmp/tools/road_py.sh -m pytest roads/tests
source "$(dirname "${BASH_SOURCE[0]}")/settings.sh"
[ -x "$W/engine/bin/python" ] || { echo "no engine yet: run engine.sh"; exit 1; }
"$W/engine/bin/python" "$@"
