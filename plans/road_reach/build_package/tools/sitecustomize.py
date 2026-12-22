"""
Loaded by every Python of the run, since settings.sh puts tmp/tools on PYTHONPATH. The venv puts the main folder on
sys.path, so the main folder's code could be imported instead of the worktree's: it leaves here. And a MongoClient
made without an address, as the tests of data/db_connect.py make one, goes to this run's port, not to the owner's.
"""
import os
import sys

MAIN = os.environ.get('MAIN_FOLDER')
if MAIN:
    sys.path[:] = [path for path in sys.path if os.path.realpath(path) != os.path.realpath(MAIN)]

try:
    import pymongo
except ImportError:  # a Python without pymongo can't reach any database
    pass
else:
    pymongo.MongoClient.PORT = int(os.environ['DB_PORT'])
