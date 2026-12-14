"""Insert two balanced scan chains into the lowered accumulator netlist."""
import json
from pathlib import Path

B = Path("build")
m = json.loads((B/"base.json").read_text())["modules"]["accumulator"]
p = {k: v["bits"] for k, v in m["ports"].items()}
inputs = p["q"] + p["data"] + p["op"] + p["rst"]
assert len(inputs) == len(set(inputs)) == 15
regs, gates = {}, {}
expr = {"AND":"{} & {}", "OR":"{} | {}", "XOR":"{} ^ {}",
        "NOT":"~{}", "MUX":"{2} ? {1} : {0}"}
for cell in m["cells"].values():
    ports = cell["connections"]
    assert all(len(bits) == 1 for bits in ports.values())
    c = {k:v[0] for k,v in ports.items()}
    kind = cell["type"][2:-1]
    if kind == "DFF_P":
        assert c["C"] == p["clk"][0] and c["Q"] not in regs
        regs[c["Q"]] = c["D"]
    else:
        assert kind in expr and c["Y"] not in gates
        gates[c["Y"]] = (kind, [c[k] for k in "ABS" if k in c])
assert set(regs) == set(p["q"])
outputs = [regs[q] for q in p["q"]]
known = set(inputs) | {"0","1"}
ordered = []
while gates:
    ready = sorted(y for y,(_,args) in gates.items() if known.issuperset(args))
    if not ready:
        raise ValueError("cycle or missing driver")
    for y in ready:
        ordered.append((y,*gates.pop(y)))
        known.add(y)

def wire(n):
    return f"n{n}" if isinstance(n,int) else "1'b"+n

lines = ["module scanned(input clk, rst, se, input [1:0] si, op,",
         "  input [3:0] data, output [7:0] q, output [1:0] so);",
         "  wire [14:0] src = {rst,op,data,q};"]
for i,n in enumerate(inputs):
    lines.append(f"  wire n{n} = src[{i}];")
for y,kind,args in ordered:
    lines.append(f"  wire n{y} = "+expr[kind].format(*map(wire,args))+";")
for i,d in enumerate(outputs):
    prev = f"si[{i//4}]" if i%4 == 0 else f"q[{i-1}]"
    lines.append(f"  scan_ff ff{i}(clk,se,{prev},{wire(d)},q[{i}]);")
lines += ["  assign so = {q[7],q[3]};","endmodule"]
(B/"scanned.v").write_text("\n".join(lines)+"\n")
(B/"cone.json").write_text(json.dumps([inputs,ordered,outputs]))
