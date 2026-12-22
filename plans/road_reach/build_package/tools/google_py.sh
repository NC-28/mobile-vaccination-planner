# google_py.sh: Python with this run's settings and the Google key, for a try of routes by road, such as:
# bash tmp/tools/google_py.sh tmp/tools/pilot.py 36007
source "$(dirname "${BASH_SOURCE[0]}")/settings.sh"
source "$(dirname "${BASH_SOURCE[0]}")/google.sh"
python "$@"
