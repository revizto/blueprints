#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Revizto API Examples
====================
Examples that call the Revizto REST API from your own computer. Run this file and the home page opens in your browser:

    python revizto_api_examples.py

Python 3.10 or newer. Standard library only, except that Issue Creator from Photos also needs Pillow and pyproj (see
requirements.txt). Nothing is sent anywhere except to Revizto. Read README.md and TERMS.md first.
"""
import sys

sys.dont_write_bytecode = True  # keep the folder free of __pycache__ files

if sys.version_info < (3, 10):
    sys.exit("Revizto API Examples needs Python 3.10 or newer (this is %d.%d). See README.md." % sys.version_info[:2])

import tools  # noqa: E402
from core import server  # noqa: E402

if __name__ == "__main__":
    tools.load_all()
    server.run()
