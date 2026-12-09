"""`python3 -m aidlc_cli`: what bin/aidlc runs inside the container."""

import sys

from .cli import main

sys.exit(main())
