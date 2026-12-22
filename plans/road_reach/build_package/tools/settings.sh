# settings.sh: the start of every tool that uses Python or a database. It stops at the wrong folder or database
source "$(dirname "${BASH_SOURCE[0]}")/w.sh"
case "$PWD" in
  */.claude/worktrees/"$RUN") ;;
  *) echo "WRONG DATABASE OR FOLDER: start this in the worktree $RUN, not in $PWD"; exit 1 ;;
esac
export MONGO_URI="mongodb://127.0.0.1:$DB_PORT/" CLOUD_MONGO=1 FLASK_SKIP_DOTENV=1
case "$MONGO_URI" in
  *:27017/*|*mongodb.net*) echo "WRONG DATABASE OR FOLDER: $MONGO_URI"; exit 1 ;;
esac
# the worktree's code, not the main folder's, and nothing left behind in the repo. sitecustomize.py in tmp/tools
# takes the main folder off sys.path and gives pymongo this run's port as its default
export PYTHONPATH="$PWD:$PWD/tmp/tools" MAIN_FOLDER="${PWD%/.claude/worktrees/$RUN}"
export PYTHONDONTWRITEBYTECODE=1 PYTEST_ADDOPTS="-p no:cacheprovider" COVERAGE_FILE="$W/coverage"
source "$HOME/.venvs/sesa/bin/activate"
mkdir -p "$W"
