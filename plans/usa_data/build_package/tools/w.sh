# w.sh: the names that every tool of this run uses
RUN=usa-data                # the worktree .claude/worktrees/usa-data, on the branch worktree-usa-data
W="$HOME/.cache/$RUN"       # in WSL, for what's too big for tmp/: the database
export DB_PORT=27128        # this run's own MongoDB. 27017 is the owner's
