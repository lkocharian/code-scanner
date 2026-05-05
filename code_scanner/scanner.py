from pathlib import Path


def run(path: str) -> None:
    root = Path(path).resolve()
    print("Code Quality Report")
    print("=" * 50)
    print(f"\nScanning: {root}")
