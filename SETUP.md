# Setup — WanProject Developer Command Center

1. Create a **public** repository named `wanproject-code` in the `wanproject-code` account (the account and repository names must match). If it already exists, clone it and back up its README first. Do not install this in SmarMovie.
2. Copy the contents of this ZIP into the repository root, including the hidden `.github` folder. Keep any unrelated existing files. If merging an existing README, preserve exactly one pair of `ARCADE:START` and `ARCADE:END` HTML comments and the telemetry image reference. The banner and project links are branded for `wanproject-code`; edit if needed.
3. Commit and push to the repository's default branch (normally `main`).
4. Open Actions → WanProject Profile Command Center → Run workflow → select `auto` → Run workflow. The workflow is restricted to the default branch. If Actions are disabled, enable them in Settings → Actions → General. Ensure repository/organization policy permits the listed actions and permits the publish job to write repository contents. No manually created token is needed for the public-only default.
5. Check both `generate` and `publish` jobs, then refresh the profile. To test each game, manually run with `pacman`, `shooter` or `city` as the mode. Subsequent scheduled runs resume the calendar-based rotation.

## Design and schedule
- Black, gold and purple banner, telemetry bars, and 3D graph. Pac-Man uses its upstream GitHub-dark game theme and Space Shooter retains its original palette. These animations are non-interactive.
- Daily schedule 00:17 Malaysia time (16:17 UTC previous day). GitHub can delay or skip scheduled jobs; inactive public repositories can have schedules disabled. Run manually when needed. Rotation anchor: 2026-12-22 = Pac-Man; next day Space Shooter; next day 3D; repeat. A missed day does not shift the cycle.
- Workflow builds with read-only permissions and publishes with write permission. Only README and generated assets are staged. No force push. A concurrent update may cause publish to fail safely; re-run on the default branch.
- Only the currently selected game asset is kept in the working tree. Old versions remain in Git history, including GIFs, so the repository may grow over time.
- Statistics count authored commits over the last 365 days reachable from default branches of the account's owned public non-fork repositories, deduplicated by SHA. The API filters by author and dates, and the script rechecks the linked GitHub author and author timestamp. This excludes private repos, forks, other owners' repositories and non-default-branch-only commits. Language distribution counts primary language per public owned non-fork repository with a detected language; top seven plus other. This is not WakaTime or a measure of time spent coding. Contribution game graphs may include other contribution types, so their totals can differ. API access failures stop the build rather than publish misleading partial counts.
- No user credentials are stored. `GITHUB_TOKEN` is injected automatically by GitHub. Upstream actions currently use documented `@main` / `@latest` refs; these can change, so review and pin trusted commit SHAs for stricter supply-chain controls. Space Shooter CLI pinned to 2.0.5; no auto-push action used for it.
- Third-party projects: https://github.com/abozanona/pacman-contribution-graph ; https://github.com/czl9707/gh-space-shooter ; https://github.com/yoshi389111/github-profile-3d-contrib .

## Troubleshooting
- No workflow button: workflow file must be on default branch; check `.github/workflows/profile.yml` exists.
- 403 or permission denied: check Actions policy and job logs. Protected branches may require a different publication method, such as a PR or dedicated output branch; do not weaken protection without reviewing policy.
- Git push rejected: re-run workflow against latest default branch; no force push is needed.
- API rate limit: wait for the limit to reset, then re-run. Accounts with many repos/commits may need a caching or incremental approach.
- Image missing: check selected generator output in `generate`, and successful `publish`. GitHub image caches may briefly display older data.

## Validation
Local offline checks cover rotation, README block replacement, SVG XML and telemetry aggregation/rendering using synthetic fixtures. GitHub API access and third-party rendering must still be verified with a real workflow run on the target repository.
