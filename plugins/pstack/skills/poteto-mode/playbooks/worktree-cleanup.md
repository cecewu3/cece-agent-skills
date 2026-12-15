### Worktree and simulator cleanup

Apply the authorization limits in [poteto-mode](../SKILL.md#autonomy) first. A playbook never grants permission.

1. Inventory the authorized repository with `git worktree list --porcelain`. Record disk use, branch, current commit and upstream. Never search unrelated workspaces or private chats.
2. Inspect tracked, untracked, ignored and unpushed work for each candidate. Confirm the branch is merged into the intended base, and check with the operator which paths are active or pinned. Hold uncertain or active paths.
3. Present exact paths, evidence and expected space savings. No file, cache, branch, simulator or worktree may be removed without explicit approval for that target.
4. After approval, recheck the path and status. Use normal Git worktree removal only for a clean approved tree. Never force, recursively delete leftovers, or delete other application data. Report refusals.
5. Verify the resulting worktree list and disk use. Report removed and retained items separately.
