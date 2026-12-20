# Lessons

What the run learned about this computer, its tools and its sources, each with what to do instead. Read it before the
first command of a session. Add a line when a new trap costs a try; change a line when it's no longer true.

## The session and the shells

- A `cd` into another folder in the Bash tool moves the whole session there. Use paths from the worktree's top, a
  subshell, or `npm --prefix frontend`.
- `EnterWorktree` with a relative path fails when the session already stands in the worktree. Give the full path. If it
  answers that it's the current folder, the session is already there.
- Git Bash rewrites arguments that start with `/` before WSL sees them. Use paths relative to the worktree, or
  `export MSYS_NO_PATHCONV=1` for `/mnt/` paths.
- Inside `wsl.exe -d Ubuntu -- bash -c '...'`, `$` and quotes break easily. Put more than one WSL command into a
  script under `tmp/` and run it with `bash tmp/<script>.sh`.
- `clean.sh` (S6) runs in the Bash tool. From PowerShell, `bash` is WSL's, whose git can't read the worktree.
- `python wiki/check.py` runs in PowerShell, since it calls git on Windows.
- Some files have Windows line ends. A script that replaces several lines at once misses them: use the Edit tool, or
  read with `\r\n` turned into `\n` and write back as it was.
- In JavaScript, a replacement string reads `$'` and `$&` as special. Pass a function: `text.replace(old, () => new)`.

## The checks

- The skill `code-review` with `medium <commit>` reviews that commit itself, not the diff since it. So S4 is a new
  subagent with the workflow's first prompt, unless the phase starts at `master`'s head.
- A reviewer may call a finding minor and still name a project rule, or the other way round. The workflow's definition
  of "important" decides, and the report says why.
- Python, `make` and the tests only through `tmp/tools`. The venv adds the main folder to `sys.path`, and
  `sitecustomize.py` takes it out again and pins MongoDB to port 27128. Without it, a test once wrote to port 27017.
- `tests.sh` without folders takes about 4 minutes. Two sessions that run it at once disturb each other.
- S3 exits with 1 while check 6 fails in 38 states. That's known: read the lines for checks 1, 2, 3, 5 and 7.

## The sources

- A step that takes long keeps what it found in `tmp/cache` and stops after 9 minutes with exit 3. Run it again until
  it says it's done. Never in the background.
- The Census Geocoder needed 420 seconds for a batch of 5,000 once. 180 timed out.
- Overpass answers 406 to curl's own `User-Agent`: send "usa-data-build/1.0". A query that runs out of time answers
  200 with a `remark`, which counts as a failed try.
- Git Bash's curl refuses the certificate of pharmacy.texas.gov. WSL's curl fetches it.
- OpenStreetMap's search finds no street with a suite or unit in it, and writes directions out: "S" is "South".

## What can't be made again

- `tmp/cache` (37 MB) holds every answer the build looked up, among them 2,711 of the 3,000 searches that
  OpenStreetMap allows, and `tmp/before` holds phase 0's numbers, which phase 4 compares with. Neither is in git.
  Keep the worktree until the pull request is merged: `.claude/builds.mjs` deletes it only then.
- `tmp/tools` is a copy of the package's `tools/`. If it's missing, phase 0's command in T0.2 copies it again.
- The repo takes no phone number, no email address, and no path outside the worktree, in `state/` too.
