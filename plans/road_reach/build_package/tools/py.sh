# py.sh: Python with this run's settings, such as: bash tmp/tools/py.sh tmp/tools/county_numbers.py 36007
source "$(dirname "${BASH_SOURCE[0]}")/settings.sh"
python "$@"
