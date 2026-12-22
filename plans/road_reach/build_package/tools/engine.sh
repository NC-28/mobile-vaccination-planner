# engine.sh: the engine's own Python in W/engine, with the project's packages for tests (requirements-dev.txt, which
# brings requirements.txt) and those of roads/requirements.txt. The project's venv stays as it is. Run it again after
# roads/requirements.txt changes
source "$(dirname "${BASH_SOURCE[0]}")/settings.sh"
[ -f roads/requirements.txt ] || { echo "roads/requirements.txt is missing"; exit 1; }
start=$(date +%s)
[ -x "$W/engine/bin/python" ] || /usr/bin/python3 -m venv "$W/engine" || exit 1
"$W/engine/bin/python" -m pip install --quiet --disable-pip-version-check -r requirements-dev.txt -r roads/requirements.txt
code=$?
"$W/engine/bin/python" -m osrm extract --version
"$W/engine/bin/python" -m pytest --version
echo "engine: exit $code after $(( $(date +%s) - start )) seconds, $(du -sh "$W/engine" | cut -f1) in $W/engine"
exit $code
