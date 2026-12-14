"""Render the second transaction from the Icarus 1 ps VCD."""
from pathlib import Path
from collections import defaultdict

names = {}
trace = defaultdict(list)
time = 0
for line in Path("build/scan.vcd").read_text().splitlines():
    if line.startswith("$var"):
        _,_,width,key,name,*_ = line.split()
        names[key] = name
    if line.startswith("#"):
        time = int(line[1:])
        if time >= 180000:
            break
    elif line.startswith("b"):
        value,key = line[1:].split()
        trace[names[key]].append((time,value))
    elif line[:1] in ("0","1","x","z"):
        trace[names[line[1:]]].append((time,line[0]))

def sample(name,t):
    return [v for ts,v in trace[name] if ts<=t][-1]

svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 352">',
       '<rect width="980" height="352" rx="14" fill="#0c2031"/>']
def label(x,y,s,c="#ecf6ff",size=15):
    svg.append(f'<text x="{x}" y="{y}" text-anchor="middle" font-family="monospace" font-size="{size}" fill="{c}">{s}</text>')

label(490,28,"SCAN  /  Pattern 1     •     ADD  0xEF + 0x0E → 0xFD",size=19)
for x,w,s,c in [(100,376,"SHIFT IN","#14404b"),(476,94,"CAPTURE","#704728"),(570,376,"SHIFT OUT","#14404b")]:
    svg.append(f'<rect x="{x}" y="44" width="{w}" height="28" fill="{c}"/>')
    label(x+w/2,63,s)
for j in range(10):
    x = 100+94*j
    svg.append(f'<path d="M{x} 74 V308" stroke="#335268"/>')
    label(x,329,str(90+10*j))
label(48,329,"ns")
for row,n in enumerate(("clk","se","si","q","so")):
    y = 100+row*46
    label(48,y+5,n,"#67e7d3")
    if row<2:
        path = []
        prev = None
        for i in range(90):
            v = int(sample(n,(90+i)*1000))
            if v != prev:
                path.append(("M" if prev is None else "H")+str(100+9.4*i)+(" " if prev is None else "V")+str(y+10-20*v))
            prev = v
        svg.append(f'<path d="{" ".join(path)} H946" stroke="#5be5c5" stroke-width="2" fill="none"/>')
    else:
        for i in range(9):
            t = (90+10*i)*1000
            val = int(sample(n,t+(6000 if n=="q" else 2000)),2)
            label(147+94*i,y+5,format(val,"02X" if n=="q" else "02b"),"#ffc37e" if i==4 else "#ecf6ff")
assert int(sample("q",136000),2)==253
svg.append("</svg>")
Path("build/scan.svg").write_text("\n".join(svg)+"\n")
