# Repository Guidelines

## Project Shape

This repository wraps the upstream `lightpanda-browser` submodule. Treat
`lightpanda-browser/` as imported source and keep persistent local changes in
root-level patch files.

- `lightpanda-browser/`: upstream Zig/Rust/C browser source.
- `patches/00*.patch`: required local patches applied before all other work.
- `patches/0101-ua-profile.patch`: optional UA profile impersonation patch.
- `patches/0201-libcurl-impersonate.patch`: optional TLS/HTTP impersonation patch.
- `patches/series`: patch application and commit-stack order.
- `impersonation.zon`: build-time UA, Client Hints, and TLS/HTTP profile config.
- `scripts/apply-patches.sh`: applies base-only or full patch sets.
- `justfile`: primary local workflow commands.
- `.github/workflows/release-linux.yml`: Linux release build workflow.

## Local Workflow

Run commands from the repository root unless a recipe changes directory for
you.

- `just apply`: apply all patches into `lightpanda-browser/`.
- `just apply-base`: apply only required `0000`-series patches.
- `just unapply`: reverse applied patches and return the submodule to upstream.
- `just check-patches`: verify base patches apply first, then optional patches
  apply on top in a temporary worktree without changing the current checkout.
- `just branch-from-patches [branch]`: create one editable commit per patch.
- `just patches-from-branch`: export the current commit stack to patch files.
- `just download-v8`: fetch Lightpanda's matching prebuilt V8 archive.
- `just download-curl-impersonate`: fetch and verify the pinned static archive.
- `just test <filter>`: apply patches, fetch prebuilt dependencies, and run a
  focused Zig test.
- `just build-release`: apply patches, fetch prebuilt dependencies, create the
  snapshot, and build a release binary.
- `just live-test [binary] [profile]`: check the Chrome 154 network baseline and
  configured UA signals; requires Python 3 and a built binary.

Use Zig `0.17.0`, matching `lightpanda-browser/build.zig.zon`.
Local impersonation builds support Linux `x86_64` and `aarch64` and require a
Rust/C toolchain for `lightpanda-browser/src/rust`.

## Patch Maintenance

Create an editable patch stack from a clean submodule:

```bash
just branch-from-patches
```

Edit files under `lightpanda-browser/`, then amend the corresponding commit or
use interactive rebase. Keep exactly one commit per entry in `patches/series`
and preserve the `patch: <filename>` commit subjects. Do not add extra commits.
If the branch already exists, resume with
`git -C lightpanda-browser switch local/patch-stack`.

Export from a clean submodule, verify, and return to the recorded upstream
commit before committing root changes:

```bash
just patches-from-branch
just check-patches
just unapply
```

Required patches use the `0000` range and precede optional feature patches in
`patches/series`. `just apply` and `just apply-base` apply patches as uncommitted
working state; use the commit stack above to edit and export them.

Minimize patch context and avoid unrelated formatting or line movement. Add
changes to the latest suitable patch in the series when that keeps earlier
patches independent, and split hunks by concern so upstream changes are less
likely to make a patch fail or cause merge conflicts.

## Impersonation Config

The UA profile patch reads `../impersonation.zon` by default when building from
`lightpanda-browser/`. Use `-Dimpersonation_config=../path/to/file.zon` only for
alternate configs. `manual_brands` and `additional_brands` are high-entropy
inputs; low-entropy output drops dotted minor version components. Field comments
in `impersonation.zon` explain defaults and precedence. Rebuild after changes.

The live test explicitly overrides `curl_impersonate` with its registered
`chrome154` fingerprint baseline, even if the config selects another profile.
It validates generated Chromium/Google Chrome brands; manual brand lists are
not supported by this test.

## Style & Testing

Follow upstream style in touched files. For Zig, run formatting from the
submodule when needed:

```bash
make fmt
```

Prefer focused tests while editing, for example `just test Navigator`, then
broaden only when the change affects shared browser, network, or build logic.
Use `just test <filter>` instead of `make test F=...`; Makefile filters can leak
through `MAKEFLAGS` into nested dependency builds.

For changes to local scripts, run `python3 scripts/test-workflow.py` and
`shellcheck scripts/*.sh`. These checks do not build Lightpanda or use the
network.

## Commits

Commit root patch/config/workflow changes, not direct submodule edits. Keep
subjects short and imperative, mention the affected area when useful, and
include relevant verification output in PR descriptions.
