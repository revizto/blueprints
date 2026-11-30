"""Convert .vimsst, .vimctst, or .aptmpl to readable JSON."""
import sys
from converter import main

if __name__ == "__main__":
    sys.exit(main("decode"))
