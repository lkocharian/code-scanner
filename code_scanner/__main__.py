# code_scanner/__main__.py
import sys
from code_scanner.scanner import run, run_duplicates


def main():
    args = sys.argv[1:]

    if args and args[0] == "duplicates":
        path = args[1] if len(args) > 1 else "."
        run_duplicates(path)
    else:
        path = args[0] if args else "."
        run(path)


if __name__ == "__main__":
    main()
