"""Friendly top-level launcher, similar to the original one-file script."""

from run_demo import main_cli


if __name__ == "__main__":
    try:
        raise SystemExit(main_cli())
    except (EOFError, KeyboardInterrupt):
        print("\nExited.")
        raise SystemExit(0)
