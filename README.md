# lightpanda-impersonate

[Lightpanda Browser](https://github.com/lightpanda-io/browser) with patches for
User-Agent, UA Client Hints, and curl-impersonate TLS/HTTP profiles.

Pinned upstream versions: Lightpanda `1.0.7` and curl-impersonate `2.4.2`.

This is a hobby project. It changes selected browser signals, including
User-Agent, UA Client Hints, and TLS/HTTP profiles; it does not make Lightpanda
equivalent to a real browser or guarantee that it will avoid detection.
Partial impersonation can also make a client easier to fingerprint when its
claimed signals do not match its actual behavior. Use these builds at your own
risk and responsibility.

## Build

Requires `just`, Zig `0.17.0`, `git`, `make`, `curl`, and a Rust/C toolchain.
Linux release binaries support `x86_64` and `aarch64` with glibc 2.38+; musl is
unsupported.

Run from the repository root:

```bash
git submodule update --init --recursive
just build-release
lightpanda-browser/zig-out/bin/lightpanda fetch https://example.com
```

The build applies patches and downloads prebuilt V8 and checksum-verified static
curl-impersonate automatically. Run `just list` for all commands.

## Configuration

Edit [impersonation.zon](impersonation.zon) and rebuild. Comments in the file
explain each setting and its effect on UA, Client Hints, and TLS/HTTP profiles.

Override the TLS/HTTP profile for one process:

```bash
lightpanda-browser/zig-out/bin/lightpanda fetch --curl-impersonate chrome154 https://example.com
```

## Tests

```bash
just test cdp.Emulation
just live-test
```

The live test requires Python 3 and a built binary. It checks Chrome 154 TLS/HTTP
fingerprints and configured UA signals via `tls.peet.ws`.
Use `just test <filter>` for focused Zig tests.

## Patch Development

[patches/series](patches/series) defines the patch order. Patch files are the
source of truth; keep persistent changes there, not in the submodule pointer.

```bash
just branch-from-patches
# Edit lightpanda-browser/; amend the matching commit or use interactive rebase.
just patches-from-branch
just check-patches
just unapply
```

Keep one commit per patch, preserve its subject, and leave the submodule clean
before exporting. If `local/patch-stack` already exists, resume it with
`git -C lightpanda-browser switch local/patch-stack`.

For direct development without a patch branch, use `just apply` (all patches)
or `just apply-base` (required patches only), then
`just download-curl-impersonate`.
