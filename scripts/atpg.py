"""Exhaustive parallel-pattern ATPG. Bit j of each integer is experiment j."""
import json
from pathlib import Path
from collections import Counter

B = Path("build")
inputs, gates, outputs = json.loads((B/"cone.json").read_text())
N = 1 << len(inputs)
ALL = (1 << N)-1
# Alternating runs of 2**i zeroes and ones for input i.
stim = {n: ALL // ((1 << (1 << i))+1) << (1 << i) for i,n in enumerate(inputs)}
stim.update({"0":0, "1":ALL})

def evaluate(site=None, stuck=0):
    value = stim.copy()
    value[site] = ALL if stuck else 0
    for y,kind,args in gates:
        if y == site:
            continue
        a,*r = [value[j] for j in args]
        if kind == "AND": v = a & r[0]
        elif kind == "OR": v = a | r[0]
        elif kind == "NOT": v = ALL ^ a
        elif kind == "XOR": v = a ^ r[0]
        elif kind == "MUX": v = a ^ ((a ^ r[0]) & r[1])
        else: raise ValueError(kind)
        value[y] = v
    return [value[d] for d in outputs]

good = evaluate()
sites = inputs + [y for y,_,_ in gates]
masks = {}
for site in sites:
    for bit in (0,1):
        mask = 0
        for a,b in zip(good,evaluate(site,bit)):
            mask |= a ^ b
        masks[site,bit] = mask

# Each detectable fault contributes its lowest-index witness. Remove duplicates.
def first(m):
    return (m & -m).bit_length()-1

raw = sorted({first(m) for m in masks.values() if m})
hits = {v:{f for f,m in masks.items() if (m >> v)&1} for v in raw}
target = {f for f,m in masks.items() if m}
remaining = target.copy()
patterns = []
while remaining:
    # Bit-sliced addition counts new detections at every vector in parallel.
    counts = [0]*len(remaining).bit_length()
    for f in remaining:
        carry = masks[f]
        for i,total in enumerate(counts):
            counts[i],carry = total ^ carry, total & carry
            if not carry:
                break
    candidates = ALL
    for plane in reversed(counts):
        if candidates & plane:
            candidates &= plane
    best = first(candidates)
    hits[best] = {f for f,m in masks.items() if (m >> best)&1}
    assert hits[best] & remaining
    patterns.append(best)
    remaining -= hits[best]
# Reverse deletion makes this cover irredundant, without claiming optimality.
for v in patterns[::-1]:
    if set().union(*(hits[w] for w in patterns if w != v)) == target:
        patterns.remove(v)
assert set().union(*(hits[v] for v in patterns)) == target

def response(v):
    return sum(((m >> v)&1)<<i for i,m in enumerate(good))

vectors = ["stimulus_hex,capture_hex,new_faults,cumulative"]
covered = set()
for v in patterns:
    new = hits[v]-covered
    covered |= new
    vectors.append(f"{v:04x},{response(v):02x},{len(new)},{len(covered)}")
(B/"patterns.csv").write_text("\n".join(vectors)+"\n")
(B/"patterns.hex").write_text("".join(f"{v:04x}{response(v):02x}\n" for v in patterns))
faults = ["net,stuck,detecting_vectors,first_compacted_index"]
for f,m in masks.items():
    j = next((i for i,v in enumerate(patterns) if f in hits[v]),"-")
    faults.append(f"n{f[0]},{f[1]},{m.bit_count()},{j}")
(B/"faults.csv").write_text("\n".join(faults)+"\n")
# Force only a combinational stem. Release before serial unload.
with (B/"inject.svh").open("w") as fp:
    print(f"localparam NP={len(patterns)}, NF={len(masks)};",file=fp)
    print("task inject(input integer id, input bit active); begin case(id)",file=fp)
    for i,(n,b) in enumerate(masks):
        print(f"{i}: if(active) force dut.n{n}=1'b{b}; else release dut.n{n};",file=fp)
    print("default: $fatal(1); endcase end endtask",file=fp)
(B/"expected.hex").write_text("".join(f"{int(f in hits[v])}\n" for f in masks for v in patterns))
stats = dict(gates=dict(Counter(g[1] for g in gates)),vectors=N,sites=len(sites),
             faults=len(masks),detected=len(target),untestable=len(masks)-len(target),
             sa0=sum(b==0 for _,b in target),sa1=sum(b==1 for _,b in target),
             unique=len(raw),compact=len(patterns))
print(stats)
(B/"coverage.json").write_text(json.dumps(stats,indent=2)+"\n")
