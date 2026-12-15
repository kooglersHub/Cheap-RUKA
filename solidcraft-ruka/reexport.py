"""Re-serialize three Onshape solids with OCC's STEP surface trims."""

import sys
from pathlib import Path

import FreeCAD  # noqa: F401
import Part

for filename in sys.argv[1:]:
    source = Path(filename)
    shape = Part.read(str(source))
    if len(shape.Solids) != 1:
        raise ValueError(source)
    shape.exportStep(str(Path.cwd() / source.name))
