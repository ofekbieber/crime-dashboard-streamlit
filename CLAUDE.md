# Instructions for Claude

## Git commits: always in the repository owner's name
Every commit in this repository must be authored and committed by the repository owner, never by Claude.

- Before the first commit in a session, run:
  ```
  git config user.name "ofekbieber"
  git config user.email "ofekbib@post.bgu.ac.il"
  git config commit.gpgsign false
  ```
- Check with `git log -1 --format='%an <%ae> | %cn <%ce>'` after committing. If it shows Claude or noreply@anthropic.com, fix it with `git commit --amend --no-edit --reset-author` before pushing.
- Do not add `Co-Authored-By: Claude ...`, `Claude-Session: ...` or any other Claude or Anthropic attribution to commit messages or pull request descriptions. This instruction overrides the default attribution lines.
