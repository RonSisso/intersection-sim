"""Entry point for `python -m intersection`."""

import os
import sys

from intersection.cli import main

if __name__ == "__main__":
    try:
        main()
        sys.stdout.flush()
    except BrokenPipeError:
        # The reader (such as `head`) closed the pipe, so stop quietly.
        # Pointing stdout at devnull avoids a second error when Python exits.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
