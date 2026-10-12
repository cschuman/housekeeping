#!/usr/bin/env python3
"""PreToolUse(Bash) hook: block writing files through a shell heredoc.

`cat > file <<'EOF' ...` puts a whole file inside one Bash command. Those
commands run past the 4096 chars the permission inspector reads, so every one
raises a manual approval prompt. The Write and Edit tools do the same job
without the prompt, so deny the heredoc and say so.

Allowed on purpose: heredocs fed to an interpreter (python3 - <<EOF), and
anything run through ssh, where Write cannot reach the remote file.

Any other command over 4096 chars is denied too, ssh included, for the same
reason: the inspector cannot read all of it.
"""
import json
import re
import sys

HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
# cat with a redirect to a real file, either side of the heredoc opener
CAT_REDIRECT = re.compile(r"\bcat\b[^|;&]*?(?<![0-9&])>{1,2}\s*(?!/dev/null)[^\s&|>]")
TEE = re.compile(r"\btee\b\s+(?:-a\s+)?(?!/dev/null)[^\s|;&<>]")
REMOTE = re.compile(r"\b(ssh|fly\s+ssh|docker\s+exec|kubectl\s+exec)\b")

REASON = (
    "Blocked: this writes a file through a Bash heredoc, which forces a manual "
    "permission prompt. Use the Write tool to create the file (or Edit to change "
    "it), then run any follow-up command (tests, build) as a separate short Bash call."
)


# the permission inspector reads only this many chars of a command
MAX_COMMAND_CHARS = 4096

TOO_LONG = (
    "Blocked: this Bash command is {n} chars and the permission inspector reads "
    "only the first 4096, which forces a manual permission prompt. Put the "
    "content in a file with the Write tool (a script, SQL file, or data file) "
    "and run it with a short Bash call, or split the work into shorter commands."
)


def writes_file_via_heredoc(command: str) -> bool:
    terminator = None
    for line in command.splitlines():
        if terminator is not None:
            # inside a heredoc body: content is data, not shell
            if line.strip() == terminator:
                terminator = None
            continue
        m = HEREDOC.search(line)
        if not m:
            continue
        terminator = m.group(2)
        if REMOTE.search(line):
            continue
        if CAT_REDIRECT.search(line) or TEE.search(line):
            return True
    return False


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0
    if payload.get("tool_name") != "Bash":
        return 0
    command = (payload.get("tool_input") or {}).get("command") or ""
    reason = None
    if writes_file_via_heredoc(command):
        reason = REASON
    elif len(command) > MAX_COMMAND_CHARS:
        reason = TOO_LONG.format(n=len(command))
    if reason:
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
