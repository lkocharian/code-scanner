import sys
from code_scanner.scanner import run


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "."
    run(path)


if __name__ == "__main__":
    main()
