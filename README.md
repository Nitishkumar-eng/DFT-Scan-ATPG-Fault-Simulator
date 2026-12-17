# ![DFT-enabled digital subsystem with scan chains, ATPG and fault simulation · 245 / 248 stuck-at faults detected](docs/overview.svg)

[![Scan, ATPG and timing](https://github.com/Nitishkumar-eng/DFT-Scan-ATPG-Fault-Simulator/actions/workflows/dft.yml/badge.svg?branch=main)](https://github.com/Nitishkumar-eng/DFT-Scan-ATPG-Fault-Simulator/actions/workflows/dft.yml) [![MIT](https://img.shields.io/badge/license-MIT-087f70)](LICENSE)

**[Inspect the three redundant faults and the detecting vectors](reports/faults.csv)**  
[Scan architecture](#architecture) · [Run locally](#run-locally) · [Engineering portfolio](https://github.com/Nitishkumar-eng)

An eight-bit accumulator demonstrates how scan insertion changes controllability, observability and implementation cost. Ten patterns detect **245 of 248 single stuck-at faults (98.79%)** in the functional logic. All three remaining faults are redundant under the stated model.

[Generated scan circuit](reports/scanned.v) · [Fault list](reports/faults.csv) · [Pattern set](reports/patterns.csv) · [Timing comparison](reports/timing.md)

| Verification | Details |
|---|---|
| Run locally | `make check` on Debian 13 after [setup](#run-locally) |
| Regression | 1,024 sequential cycles, 32,768 capture combinations and 2,480 fault-pattern comparisons |
| Scope | Two four-cell scan chains, one clock and a two-state combinational fault model |

## Architecture

```mermaid
flowchart TD
  A["Accumulator RTL"] --> B["Yosys gate netlist"]
  B --> C["Scan insertion"]
  B --> D["Baseline mapping"]
  C --> E["Scan RTL"]
  C --> F["Combinational graph"]
  F --> G["ATPG and compaction"]
  E --> H["Icarus fault injection"]
  G --> H
  E --> I["Scan mapping"]
  D --> J["Area and OpenSTA timing"]
  I --> J
  H --> K["Coverage and waveform"]
```

[The accumulator](rtl/accumulator.v) loads a zero-extended nibble, adds it modulo 256, rotates left by one and XORs the nibble, or holds its value for opcodes 0 through 3 respectively. Synchronous reset clears the state during functional operation.

[Yosys](scripts/lower.ys) lowers the design to single-bit gates and positive-edge registers. The flow resolves unspecified internal values to zero. [Insertion](scripts/insert.py) identifies each D and Q connection, checks the common clock and orders the cells by output bit. It replaces all eight registers with [muxed scan flip-flops](rtl/scan_ff.v). The generator targets this port layout and fails on unsupported gates.

| Chain | Serial input | Register order | Serial output |
|---|---|---|---|
| 0 | si[0] | q[0] → q[1] → q[2] → q[3] | so[0] |
| 1 | si[1] | q[4] → q[5] → q[6] → q[7] | so[1] |

## Shift, capture and unload

![Simulation showing four shift clocks, one capture and four unload clocks](reports/scan.svg)

The second pattern loads **0xEF** in four clocks with scan enable high, most significant bit of each nibble first. With scan enable low, one rising edge adds **0x0E**, giving **0xFD**. Four more shifts expose the pairs `11 11 10 11`. Read the upper bits of those pairs as 1111 and the lower bits as 1101. The waveform samples SI and SO before the rising edge and Q after it. Each test takes nine clocks without overlapping load and unload.

## Fault coverage and compaction

[Python ATPG](scripts/atpg.py) packs every combination of eight state bits, four data bits, two opcode bits and reset into 32,768-bit truth tables. A bitwise difference at any functional D input identifies a detecting pattern. Each fault clamps one stem for the entire combinational evaluation.

| Fault class | Detected | Total | Coverage |
|---|---:|---:|---:|
| Stuck-at-0 | 124 | 124 | 100% |
| Stuck-at-1 | 121 | 124 | 97.58% |
| Combined | 245 | 248 | 98.79% |

The 124 sites comprise 109 generic gate outputs and 15 functional input stems including the state feedback. Each stem drives all of its functional fanouts. Scan hardware, clock, individual fanout branches, mapped-cell internals, multiple faults and delay faults are outside the denominator. Scan shifting is checked separately.

The lowest-index witness for each detectable fault gives **44 distinct vectors**. Greedy set cover over the full input space selects the vector detecting the most uncovered faults, breaking ties by lowest index. A reverse deletion pass removes redundant patterns. The final **10 vectors** reduce pattern count by **77.27%** and test time from 396 to 90 clocks at unchanged coverage. Global minimality is unproven.

In [patterns.csv](reports/patterns.csv), each hexadecimal stimulus packs `{rst, op[1:0], data[3:0], q[7:0]}`. The capture column gives the expected state. In [faults.csv](reports/faults.csv), indices start at zero and a dash means no witness exists.

### Why three faults escape

The synthesized decoder groups the four opcodes into two pairs. Their select signals n81 and n84 feed n85 through an OR gate. Every binary opcode selects one group, so n85 is always high. A stuck-at-1 on any of these three stems leaves the result unchanged. These names refer to the [checked-in netlist](reports/scanned.v).

The [SystemVerilog bench](tb/test.sv) compares the original and scanned designs against an arithmetic model, checks every state and input combination, then forces and releases each stem in Icarus. It compares every compacted detection bit against Python using serial unload. For each undetected fault it exhausts all 32,768 combinations again, inspecting the captured register directly.

## Area and timing overhead

| Metric | Original | Scan | Change |
|---|---:|---:|---:|
| Mapped cell area | 105.070 µm² | 113.582 µm² | +8.10% |
| Functional setup slack | 1.34728 ns | 1.34616 ns | −1.12 ps |
| Estimated limiting period | 0.65272 ns | 0.65384 ns | +0.17% |

Both mappings use Yosys and ABC with the Nangate45 typical library. The scan implementation uses mux logic and ordinary DFFs. [OpenSTA constraints](scripts/timing.tcl) use a 2 ns ideal clock, 0.2 ns I/O delays, 0.05 ns input transition and 5 fF output load. Scan enable is fixed low for functional analysis. The limiting paths start at data inputs. The reported period estimate is clock period minus setup slack. Register-only paths are reported separately. Mapping changes logic factoring, so individual register paths can improve even as area grows.

[Original timing](reports/accumulator.sta) · [Scan timing](reports/scanned.sta)

These are pre-layout, single-corner estimates. Routing parasitics, scan-shift hold closure and manufacturing signoff are outside this experiment.

## Run locally

Use Debian trixie with Python 3, Icarus Verilog 12, Yosys 0.52 and OpenSTA 2.0.17. Python uses only the standard library.

```sh
sudo apt-get update
sudo apt-get install -y make curl ca-certificates iverilog yosys=0.52-2 opensta python3
make check
```

- `make test` runs insertion, ATPG, simulation and VCD rendering offline.
- `make synth` downloads the Liberty file with a pinned SHA-256 digest and analyzes both designs. For offline use, place the matching file at `build/typ.lib`.
- `make check` runs both and compares coverage, fault and pattern tables, waveform and timing against the published baselines.
- `make reports` updates the baselines after an intentional design change.
- `gtkwave build/scan.vcd` opens the fault-free compacted scan transactions if GTKWave is installed.

[GitHub Actions](.github/workflows/dft.yml) runs the checks on pushes, pull requests and manual dispatch. The artifact contains logs, mapped netlists, patterns, timing paths and waveforms.
