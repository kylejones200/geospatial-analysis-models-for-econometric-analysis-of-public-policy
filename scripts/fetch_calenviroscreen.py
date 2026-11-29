"""Rebuild data/ from CalEnviroScreen 5.0; the article's "Refresh locally" step calls this.

Same as ``python -m geopolicy fetch``. Works after ``pip install -r requirements.txt``
without installing the package, so ``src/`` is put on the import path here.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from geopolicy.cli import main  # noqa: E402 - needs the path set above

if __name__ == "__main__":
    raise SystemExit(main(["fetch", *sys.argv[1:]]))
