# w.sh: the names that every tool of this run uses
RUN=road-reach              # the worktree .claude/worktrees/road-reach, on the branch worktree-road-reach
W="$HOME/.cache/$RUN"       # in WSL, for what's too big for tmp/: the database, the engine, the road files
export DB_PORT=27138        # this run's own MongoDB. 27017 is the owner's
