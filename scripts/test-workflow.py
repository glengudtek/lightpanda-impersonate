#!/usr/bin/env python3
"""Check local patch workflows and live-test preconditions without network access."""

import os
import runpy
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parent


def run(*args: str, cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    result = subprocess.run(args, cwd=cwd, text=True, capture_output=True)
    if check and result.returncode:
        raise AssertionError(f"{args}:\n{result.stdout}{result.stderr}")
    return result


def check_patch_workflow(root: Path) -> None:
    submodule = root / "lightpanda-browser"
    submodule.mkdir()
    patches = root / "patches"
    patches.mkdir()
    shutil.copytree(SCRIPTS, root / "scripts")
    for repo in (root, submodule):
        run("git", "init", "-q", cwd=repo)
        run("git", "config", "user.name", "Workflow Test", cwd=repo)
        run("git", "config", "user.email", "workflow@example.invalid", cwd=repo)

    source = submodule / "file"
    upstream = "".join(f"line {n}\n" for n in range(12))
    source.write_text(upstream)
    run("git", "add", "file", cwd=submodule)
    run("git", "commit", "-qm", "upstream", cwd=submodule)
    base = run("git", "rev-parse", "HEAD", cwd=submodule).stdout.strip()

    first = upstream.replace("line 5", "first 5")
    source.write_text(first)
    (patches / "0001-first.patch").write_text(run("git", "diff", cwd=submodule).stdout)
    run("git", "add", "file", cwd=submodule)
    run("git", "commit", "-qm", "first", cwd=submodule)
    second = first.replace("line 6", "second 6")
    source.write_text(second)
    (submodule / "extra").write_text("new file\n")
    run("git", "add", "file", "extra", cwd=submodule)
    (patches / "0201-second.patch").write_text(run("git", "diff", "--cached", cwd=submodule).stdout)
    run("git", "commit", "-qm", "second", cwd=submodule)
    run("git", "switch", "--detach", base, cwd=submodule)
    (patches / "series").write_text("0001-first.patch\n0201-second.patch\n")
    run("git", "add", "lightpanda-browser", cwd=root)
    run("git", "commit", "-qm", "record upstream", cwd=root)

    apply = str(root / "scripts/apply-patches.sh")
    stack = str(root / "scripts/patch-stack.sh")
    assert run(apply, "--unknown", cwd=root, check=False).returncode != 0
    assert source.read_text() == upstream
    for _ in range(2):
        run(apply, "--base-only", cwd=root)
        assert source.read_text() == first
    for _ in range(2):
        run(apply, cwd=root)
        assert source.read_text() == second
    run(apply, "--base-only", cwd=root)
    assert source.read_text() == second
    run(stack, "check", cwd=root)
    assert source.read_text() == second
    run(stack, "upstream", cwd=root)
    assert source.read_text() == upstream and not (submodule / "extra").exists()

    run(apply, "--base-only", cwd=root)
    run(stack, "upstream", cwd=root)
    assert source.read_text() == upstream
    run(stack, "branch-from-patches", cwd=root)
    assert run(stack, "branch-from-patches", cwd=root, check=False).returncode != 0
    run(apply, cwd=root)
    updated = second.replace("second 6", "updated 6")
    source.write_text(updated)
    run("git", "add", "file", cwd=submodule)
    run("git", "commit", "--amend", "--no-edit", "--quiet", cwd=submodule)
    run(stack, "patches-from-branch", cwd=root)
    run(stack, "check", cwd=root)
    run(stack, "upstream", cwd=root)
    run(apply, cwd=root)
    assert source.read_text() == updated
    run(stack, "upstream", cwd=root)
    assert source.read_text() == upstream
    assert not run("git", "status", "--porcelain", cwd=submodule).stdout
    print("PASS: repeated apply, base/full stacks, branch export, check, and unapply")


def check_live_test(root: Path) -> None:
    live_test = SCRIPTS / "live-test.py"
    module = runpy.run_path(str(live_test))
    read_profile = module["expected_ua_profile"]
    source = '''// Commented build-time config.
.{
    .full_version = "123.4.5.6",
    .include_google_chrome_brand = true,
    .manual_brands = null,
    .user_agent = null,
}
'''
    config = root / "impersonation.zon"
    config.write_text(source)
    user_agent, version, chrome = read_profile(config)
    assert f"Chrome/{version.split('.')[0]}.0.0.0" in user_agent and chrome
    config.write_text(source.replace(".user_agent = null", '.user_agent = ""'))
    assert read_profile(config)[0] == ""
    config.write_text(source.replace(".manual_brands = null", ".manual_brands = .{}"))
    binary = root / "unused-binary"
    binary.touch()
    result = run(sys.executable, str(live_test), "--binary", str(binary),
                 "--impersonation-config", str(config), cwd=root, check=False)
    assert result.returncode == 1 and "requires generated brands" in result.stderr
    result = run(sys.executable, str(live_test), "--binary", str(binary),
                 "--curl-profile", "unknown", cwd=root, check=False)
    assert result.returncode == 2 and "invalid choice" in result.stderr
    result = run(sys.executable, str(live_test), "--binary", str(binary),
                 "--impersonation-config", str(root / "missing.zon"), cwd=root, check=False)
    assert result.returncode == 1 and "Traceback" not in result.stderr
    print("PASS: commented config, explicit empty UA, and errors before live requests")


def check_recipe_arguments(root: Path) -> None:
    shutil.copy(SCRIPTS.parent / "justfile", root / "justfile")
    marker = root / "argument-was-executed"
    argument = f'quote" "$(touch {marker})" "'
    result = run("just", "branch-from-patches", argument, cwd=root, check=False)
    assert result.returncode != 0 and not marker.exists()
    result = run("just", "live-test", argument, cwd=root, check=False)
    assert result.returncode != 0 and not marker.exists()

    tools = root / "bin"
    tools.mkdir()
    for name, source in {
        "make": "#!/bin/sh\nexit 0\n",
        "zig": '#!/usr/bin/env python3\nimport os\nfrom pathlib import Path\nPath(os.environ["FILTER_OUTPUT"]).write_text(os.environ["TEST_FILTER"])\n',
    }.items():
        tool = tools / name
        tool.write_text(source)
        tool.chmod(0o755)
    (root / "scripts/download-curl-impersonate.sh").write_text("#!/bin/sh\nexit 0\n")
    output = root / "filter"
    environment = dict(os.environ, PATH=f"{tools}:{os.environ['PATH']}", FILTER_OUTPUT=str(output))
    subprocess.run(["just", "test", argument], cwd=root, env=environment,
                   capture_output=True, text=True, check=True)
    assert output.read_text() == argument and not marker.exists()
    print("PASS: recipe arguments remain literal, including quotes and shell syntax")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="lightpanda-workflow-test-") as directory:
        root = Path(directory)
        check_patch_workflow(root)
        check_live_test(root)
        check_recipe_arguments(root)
