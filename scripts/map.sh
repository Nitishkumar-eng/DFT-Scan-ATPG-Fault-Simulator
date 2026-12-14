#!/bin/bash
set -euo pipefail
lib=build/typ.lib
if [[ ! -s $lib ]]; then
    curl -fsSL --retry 3 https://raw.githubusercontent.com/The-OpenROAD-Project/OpenROAD-flow-scripts/master/flow/platforms/nangate45/lib/NangateOpenCellLibrary_typical.lib -o "$lib"
fi
echo "8d540a4d4cf6d09d27c87ad067857a9c0c2eeb023ab7a56e058cd3113db4e9b1  $lib" | sha256sum -c -
for top in accumulator scanned; do
    export top
    base=build/$top
    src="read_json build/base.json"
    if [[ $top == scanned ]]; then src="read_verilog rtl/scan_ff.v build/scanned.v"; fi
    yosys -ql "$base.map" -p "$src; synth -top $top -flatten -noabc; dfflibmap -liberty $lib; abc -liberty $lib; read_liberty -lib $lib; delete t:\$scopeinfo; clean -purge; check -assert -mapped; splitnets; stat -liberty $lib; write_verilog -simple-lhs -noattr -noexpr -nohex -nodec $base.mapped.v"
    sta -no_init -exit scripts/timing.tcl >"$base.sta" 2>&1
    if grep -Ei '^Error|no paths found' "$base.sta"; then exit 1; fi
done
python3 scripts/metrics.py
