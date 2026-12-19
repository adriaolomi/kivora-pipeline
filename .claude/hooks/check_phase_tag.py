"""PreToolUse hook: block `git tag phase-N` until the docs cover phase N.

docs/report.md needs a section for the phase, and docs/status.md has to name it
as the last closed one.

Reads the tool call as JSON on stdin. Exit code 2 blocks the call and sends
stderr to the agent; exit code 0 lets it through.
"""

import json
import re
import shlex
import subprocess
import sys

REPORT = "docs/report.md"
STATUS = "docs/status.md"
# A `git ... tag` at the start of a command, up to the next separator.
GIT_TAG = re.compile(r"(?:^|[;&|\n(])\s*git\b(?:\s+-\S+(?:\s+[^\s;&|-]\S*)?)*\s+tag\b([^;&|\n]*)")
TAKES_VALUE = {"-m", "--message", "-F", "--file", "-u", "--local-user", "--cleanup"}
NOT_CREATING = {"-d", "--delete", "-l", "--list", "-v", "--verify", "--contains",
                "--no-contains", "--merged", "--no-merged", "--points-at"}


def created_phases(command):
    """Phase numbers of the phase-N tags that the command would create."""
    phases = []
    for match in GIT_TAG.finditer(command):
        try:
            words = shlex.split(match.group(1))
        except ValueError:  # quote cut by a separator inside a message
            words = match.group(1).split()
        if any(word.split("=")[0] in NOT_CREATING for word in words):
            continue
        skip = False
        for word in words:
            if skip:
                skip = False
            elif word in TAKES_VALUE or re.fullmatch(r"-[as]*[mFu]", word):
                skip = True
            elif not word.startswith("-"):
                name = re.fullmatch(r"phase-(\d+)", word)
                if name:
                    phases.append(int(name.group(1)))
                break  # the first positional argument is the tag name
    return phases


def has_section(report, phase):
    """True if a heading names the phase and has text below it."""
    inside = False
    for line in report.splitlines():
        if line.startswith("#"):
            inside = re.search(rf"\bfase {phase}\b", line, re.IGNORECASE) is not None
        elif inside and line.strip():
            return True
    return False


def last_closed_phase(status):
    """Phase number in the "Última fase cerrada" line, or None."""
    found = re.search(r"Última fase cerrada:\W*(\d+)", status)
    return int(found.group(1)) if found else None


def committed(path, cwd):
    """Content of the file in HEAD, or an empty string: a tag points to a commit."""
    shown = subprocess.run(["git", "show", f"HEAD:{path}"], capture_output=True, cwd=cwd)
    return shown.stdout.decode("utf-8") if shown.returncode == 0 else ""


def main():
    sys.stderr.reconfigure(encoding="utf-8")
    payload = json.loads(sys.stdin.buffer.read())
    phases = created_phases(payload.get("tool_input", {}).get("command", ""))
    if not phases:
        return 0
    report, status = (committed(path, payload.get("cwd")) for path in (REPORT, STATUS))
    problems = []
    for phase in phases:
        if not has_section(report, phase):
            problems.append(f"{REPORT} no tiene ningún apartado \"Fase {phase}\" con contenido")
        if last_closed_phase(status) != phase:
            problems.append(f"{STATUS} no dice \"Última fase cerrada: {phase}\"; "
                            "actualízalo entero, también el siguiente paso")
    if not problems:
        return 0
    print("Tag de fase bloqueado. En el último commit:", file=sys.stderr)
    for problem in problems:
        print(f"- {problem}.", file=sys.stderr)
    print("Corrígelo, haz commit y crea el tag en una orden aparte.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
