# code_scanner/__main__.py
import sys
from pathlib import Path

from code_scanner.scanner import run, run_duplicates


def main():
    args = sys.argv[1:]

    if args and args[0] == "duplicates":
        path = args[1] if len(args) > 1 else "."
    else:
        path = args[0] if args else "."

    root = Path(path).resolve()
    if not root.exists():
        print(f"Error: Path not found: {root}", file=sys.stderr)
        sys.exit(1)

    if args and args[0] == "duplicates":
        run_duplicates(str(root))
    else:
        run(str(root))


if __name__ == "__main__":
    main()
