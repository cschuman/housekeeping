#!/usr/bin/env python3
"""Tests for no-heredoc-write.py. Run: python3 no-heredoc-write.test.py"""
import importlib.util
import pathlib
import sys

spec = importlib.util.spec_from_file_location(
    "hook", pathlib.Path(__file__).with_name("no-heredoc-write.py"))
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)

BLOCK = [
    "cd /x/src && cat > filters.ts <<'EOF'\nimport a;\nEOF",
    "cat <<EOF > out.txt\nhi\nEOF",
    "cat >> notes.md <<-EOF\nhi\nEOF",
    "mkdir -p a && cat >a/b.py <<\"PY\"\nprint(1)\nPY\npython3 a/b.py",
    "tee config.json <<EOF\n{}\nEOF",
    "tee -a log.txt <<EOF >/dev/null\nx\nEOF",
]
ALLOW = [
    "python3 - <<'EOF'\nprint(1)\nEOF",
    "ssh casa 'cat > /tmp/x.sh' <<'EOF'\necho hi\nEOF",
    "ssh casa bash <<'EOF'\ncat > /tmp/x <<X\nhi\nX\nEOF",
    "echo hi > file.txt",
    "cat file.txt > other.txt",
    "cat <<EOF\njust printing\nEOF",
    "cat <<EOF | psql\nselect 1;\nEOF",
    "git commit -F - <<'EOF'\nmsg: cat > file <<EOF\nEOF",
    "cat > /dev/null <<EOF\nx\nEOF",
    "npm test 2>&1 | tail -5",
]

failed = 0
for cmd in BLOCK:
    if not hook.writes_file_via_heredoc(cmd):
        failed += 1
        print("FAIL should block:", cmd.splitlines()[0])
for cmd in ALLOW:
    if hook.writes_file_via_heredoc(cmd):
        failed += 1
        print("FAIL should allow:", cmd.splitlines()[0])
print(f"{len(BLOCK) + len(ALLOW) - failed}/{len(BLOCK) + len(ALLOW)} passed")
sys.exit(1 if failed else 0)
