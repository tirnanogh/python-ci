# 4. Security checks on every build, no scheduled scans

## What it depends on

When a known vulnerability should be noticed. There are two cases. A change brings in a vulnerable version, or an advisory is published for a version already in use.

## My default

The audit job runs on every build and fails it on a known vulnerability. New advisories reach the projects as Renovate security PRs, which run the build. No scheduled scan.

## The trade-offs

- When an advisory comes out for a version in use, every PR fails until the fix is merged, even unrelated ones. That's intended, it makes the fix the priority. When no fixed version exists yet, it blocks work, and the way out is to ignore that advisory by ID in the project's `ci.yml`, with the reason next to it.
- A repo nobody touches only learns about an advisory when Renovate opens a PR for it. With no fixed version, nothing tells it.

## What would change my mind

Repos that stay untouched for months but still ship. A scheduled scan would be the alarm there.
