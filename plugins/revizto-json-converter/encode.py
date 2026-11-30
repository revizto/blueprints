"""Validate readable JSON and create .vimsst, .vimctst, or .aptmpl."""
import sys
from converter import main

if __name__ == "__main__":
    sys.exit(main("encode"))
