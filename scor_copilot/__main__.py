"""Module entrypoint for `python -m scor_copilot`."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
