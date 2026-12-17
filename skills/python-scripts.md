description: Conventions for writing small runnable Python scripts in the workspace

# Python scripts
- Target Python 3.12, stdlib only.
- Script must run with `python <file>` from the workspace root.
- Print output to stdout exactly as the goal states - evals do string matching.
- After writing, verify with the `run` tool before calling finish.
