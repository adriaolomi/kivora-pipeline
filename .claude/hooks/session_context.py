"""SessionStart hook: give a new session the project status.

Whatever is printed to stdout is added to the agent's context. The status file
says what comes next; git and OpenSpec say where things really are.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR", "."))
STATUS = "docs/status.md"


def output(*command):
    """Output of a command, or a note if it is missing or fails."""
    program = shutil.which(command[0])
    if program is None:
        return f"({command[0]} no está instalado)"
    try:
        result = subprocess.run([program, *command[1:]], cwd=ROOT, capture_output=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return f"({command[0]} no responde)"
    text = result.stdout if result.returncode == 0 else result.stderr
    return text.decode("utf-8", errors="replace").strip()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    path = ROOT / STATUS
    print(f"# {STATUS}\n")
    print(path.read_text(encoding="utf-8").strip() if path.exists() else "(no existe)")
    print("\n# Estado real del repositorio\n")
    print(output("git", "status", "--short", "--branch"))
    print("\nÚltimos commits:")
    print(output("git", "log", "-5", "--format=%h%d %s"))
    print("\nOpenSpec:")
    print(output("openspec", "list"))
    print(f"\nSi {STATUS} contradice al repositorio, manda el repositorio: avisa y corrígelo.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
