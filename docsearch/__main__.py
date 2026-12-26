"""Lets the tool run as `python -m docsearch`."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
