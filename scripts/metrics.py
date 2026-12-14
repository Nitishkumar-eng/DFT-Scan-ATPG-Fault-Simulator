import re
from pathlib import Path
rows = []
for top in ("accumulator","scanned"):
    log = Path(f"build/{top}.map").read_text()
    sta = Path(f"build/{top}.sta").read_text()
    area = float(re.findall(r"Chip area for module .*: ([.0-9]+)",log)[-1])
    slack,reg = map(float,re.findall(r"([-+.0-9]+)\s+slack \(",sta))
    assert min(slack,reg) >= 0
    rows.append((area,slack,2-slack,2-reg))
out = ["| Metric | Original | Scan | Change |","|---|---:|---:|---:|"]
for label,a,b in zip(["Cell area (µm²)","Setup slack (ns)","Setup period estimate (ns)","Register path period (ns)"],*rows):
    out.append(f"| {label} | {a:.5f} | {b:.5f} | {(b/a-1):+.2%} |")
print(*out,sep="\n")
Path("build/timing.md").write_text("\n".join(out)+"\n")
