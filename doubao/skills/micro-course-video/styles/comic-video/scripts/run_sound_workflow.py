#!/usr/bin/env python3

import sys

from sound_workflow_core import log, main


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        log("Interrupted by user")
        sys.exit(130)
    except Exception as error:
        log(f"Error: {error}")
        print(str(error), file=sys.stderr)
        sys.exit(1)
