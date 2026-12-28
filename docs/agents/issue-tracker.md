# GitHub Issues

Use `gh` for issues and specs. Before creating an issue, run
`gh repo view --json nameWithOwner` and verify `dy7267762-blip/YieldGuard`.
Keep confidential assignment files, personal details and secrets out of public issues.

- Publish with `gh issue create --title "..." --body "..."`.
- Read with `gh issue view <number> --comments` or `gh issue list`.
- Use `--parent` for sub-issues and `--blocked-by` for dependencies.
  If unavailable, write `Part of #N` or `Blocked by: #N` in the issue body.
- Start work only when all blockers are closed.
- Change labels with `gh issue edit` using `--add-label` or `--remove-label`.
- Explain the resolution with `gh issue comment` before `gh issue close`.

For wayfinding, use a `wayfinder:map` issue and typed sub-issues.
Claim the first unassigned, open, unblocked child in map order.
Record the answer, close the child and link the decision from the map.

**PRs as a request surface: no.**
