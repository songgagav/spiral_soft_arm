"""Convert a STEP file to IGES using OCP, so SolidWorks' IGES translator can be tested
(a different translator from the broken STEP one)."""
import sys
from pathlib import Path

from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.IGESControl import IGESControl_Writer, IGESControl_Reader
from OCP.Interface import Interface_Static
from OCP.IFSelect import IFSelect_ReturnStatus

src = Path(sys.argv[1])
dst = Path(sys.argv[2])

r = STEPControl_Reader()
st = r.ReadFile(str(src))
if st != IFSelect_RetDone:
    print("READ FAILED", st)
    sys.exit(1)
r.TransferRoots()
shape = r.OneShape()

Interface_Static.SetCVal_s("write.iges.brep.mode", "1")   # faceted (brep mode off)
Interface_Static.SetIVal_s("write.iges.brep.mode", 0)
w = IGESControl_Writer()
w.AddShape(shape)
status = w.Write(str(dst))
print("write status:", status, "->", dst, dst.stat().st_size if dst.exists() else "MISSING")
