# 7. Auto-merge patch and minor, wait 3 days except for security fixes, majors need a human

## What it depends on

How much the tests can be trusted, and where a person's time is best spent.

## My default

- Patch and minor updates are grouped in one PR a week and merged alone if CI passes.
- Every update waits 3 days after its release. A broken or malicious release is often found and pulled in that time, by others.
- Security fixes skip the wait and the weekly schedule. Waiting 3 days would leave a known hole open for 3 days. After that they follow the same rules as any update. A patch or minor merges alone if CI passes, a major waits for me.
- Majors get one PR each and wait for me.
- Python version updates too, with the `major` label. Renovate counts 3.14 to 3.15 as a minor, but for Python it can remove things like a major does. CI also tests a fixed list of versions, so its green build doesn't cover the new one until I add it there.
- `main` requires the CI checks, so nothing merges on a red build.
- Every merged update sends me an email with the packages and their versions. Merging alone doesn't mean merging unseen.
- A PR that waits for a person is assigned to them, majors when they open, the others when their checks fail. Each project names its own assignees in its `renovate.json`, since who looks after a project isn't the shared policy's business. A comment then says what the update is, why it waits and what CI says, because GitHub's assignment email doesn't.

## The trade-offs

- The update type is a guess at the risk, made by the library's author. A minor can break things, a major can change nothing I use.
- 3 days late on regular fixes. That's the price of not being the first to install a bad release.
- A security fix is a fresh release nobody has had time to vet. I take that risk because the hole is known and public, while a bad release is only a possibility. The next step narrows it. A security fix that isn't a simple patch, or that fails CI, will get a summary from the agent and wait for me (see [the classes of problems](../failure-classes.md#planned-security-fixes-that-arent-clear-cut)).
- A project that forgets its `assignees` has nobody told about a PR that waits.
- An assignment is sent once, with no reminder. After that, a PR I forgot only shows in GitHub's list of what's assigned to me.
- Auto-merge is only as good as the tests. A change they don't exercise goes in silently.

## What would change my mind

Weak tests on a project. I'd stop auto-merging minors there. The other way, snapshots of what my code actually gets from each dependency would let even a major merge alone when nothing I use changed. That's one of the ideas not built yet.

### Who is told

One person looks after these projects, so one line per project is enough. Not built, but this is how it would grow:

| Need | Extension |
|---|---|
| Other people on one project | Edit its `assignees` |
| Different people per folder | A `CODEOWNERS` file and Renovate's `assigneesFromCodeOwners` |
| One list for a whole organization | The organization's own Renovate preset, which extends this one and adds `assignees`. The merge email would need to learn to read it |
| The team in charge of git and security by default | Look up the repo's admins when a project names nobody. To check first, whether a workflow's token may list them |
