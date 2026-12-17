# 7. Auto-merge patch and minor, wait 3 days except for security fixes, majors need a human

## What it depends on

How much the tests can be trusted, and where a person's time is best spent.

## My default

- Patch and minor updates are grouped in one PR a week and merged alone if CI passes.
- Every update waits 3 days after its release. A broken or malicious release is often found and pulled in that time, by others.
- Security fixes skip the wait and the weekly schedule. Waiting 3 days would leave a known hole open for 3 days. After that they follow the same rules as any update. A patch or minor merges alone if CI passes, a major waits for me.
- Majors get one PR each and wait for me.
- Python version updates too. Renovate counts 3.14 to 3.15 as a minor, but CI tests a fixed list of versions, so its green build wouldn't cover the new one.
- `main` requires the CI checks, so nothing merges on a red build.

## The trade-offs

- The update type is a guess at the risk, made by the library's author. A minor can break things, a major can change nothing I use.
- 3 days late on regular fixes. That's the price of not being the first to install a bad release.
- A security fix is a fresh release nobody has had time to vet. I take that risk because the hole is known and public, while a bad release is only a possibility. The next step narrows it. A security fix that isn't a simple patch, or that fails CI, will get a summary from the agent and wait for me (see [the classes of problems](../failure-classes.md#planned-security-fixes-that-arent-clear-cut)).
- Auto-merge is only as good as the tests. A change they don't exercise goes in silently.

## What would change my mind

Weak tests on a project. I'd stop auto-merging minors there. The other way, snapshots of what my code actually gets from each dependency would let even a major merge alone when nothing I use changed. That's one of the ideas not built yet.
