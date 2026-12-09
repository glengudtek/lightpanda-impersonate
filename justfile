set shell := ["bash", "-c"]
set tempdir := "/tmp"

lp := "lightpanda-browser"

default: list

# Show available recipes.
list:
	@just --list

# Apply required 0000-series patches into lightpanda-browser.
apply-base:
	./scripts/apply-patches.sh --base-only

# Apply all root patches into lightpanda-browser.
apply:
	./scripts/apply-patches.sh

# Return to the recorded upstream commit, reversing any applied patch prefix.
unapply:
	./scripts/patch-stack.sh upstream

# Create an editable local branch with one commit per patch.
[positional-arguments]
branch-from-patches branch="local/patch-stack":
	./scripts/patch-stack.sh branch-from-patches "$1"

# Export the current patch branch commits back to patches/.
patches-from-branch:
	./scripts/patch-stack.sh patches-from-branch

# Show root and submodule status.
status:
	git status --short
	git -C {{lp}} status --short

# Show root and submodule diffs.
diff:
	git diff -- . ':!{{lp}}'
	git -C {{lp}} diff --no-ext-diff

# Verify required patches apply first, then optional patches apply on top.
check-patches:
	./scripts/patch-stack.sh check

# Download Lightpanda's matching prebuilt V8 archive.
download-v8:
	cd {{lp}} && make download-v8

# Download the pinned static libcurl-impersonate archive for this host.
download-curl-impersonate:
	./scripts/download-curl-impersonate.sh

# Apply patches, fetch matching dependencies, and run a filtered Zig test.
[positional-arguments]
test filter:
	#!/usr/bin/env bash
	set -euo pipefail
	./scripts/apply-patches.sh
	./scripts/download-curl-impersonate.sh
	cd lightpanda-browser
	make download-v8
	TEST_FILTER="$1" zig build -Ddev_fast=false test -freference-trace

# Build a release binary using the patched tree and prebuilt V8.
build-release:
	#!/usr/bin/env bash
	set -euo pipefail
	./scripts/apply-patches.sh
	./scripts/download-curl-impersonate.sh
	cd lightpanda-browser
	make download-v8
	zig build -Doptimize=fast snapshot_creator -- src/snapshot.bin
	zig build -Dsnapshot_path=../../snapshot.bin -Doptimize=fast

# Check the Chrome 154 TLS/HTTP2 baseline and configured UA signals.
[positional-arguments]
live-test binary="lightpanda-browser/zig-out/bin/lightpanda" profile="chrome154":
	python3 scripts/live-test.py --binary "$1" --curl-profile "$2" --impersonation-config impersonation.zon

# Remove normal build outputs while preserving slow dependency caches.
clean-build:
	rm -rf {{lp}}/zig-out {{lp}}/.zig-cache {{lp}}/src/snapshot.bin

# Remove interrupted V8 source-build caches, preserving prebuilt-v8.
clean-source-v8:
	rm -rf {{lp}}/.lp-cache/v8-* {{lp}}/.lp-cache/depot_tools-*
