#!/usr/bin/env python3
"""look: what the window asks of this machine for its list of skills, as about.py says it: the plugins that are on, and the address of the repository."""
import sys

sys.dont_write_bytecode = True  # the folder of a kit holds only what its author wrote
__import__("about")  # it prints them
