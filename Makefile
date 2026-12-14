SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
.PHONY: all test synth clean reports check

all: test synth

build/base.json: rtl/accumulator.v scripts/lower.ys
	mkdir -p build
	yosys -ql build/lower.log scripts/lower.ys

build/scanned.v: build/base.json scripts/insert.py
	python3 scripts/insert.py

test: build/scanned.v
	python3 scripts/atpg.py
	iverilog -g2012 -Ibuild -s test -o build/test rtl/*.v build/scanned.v tb/test.sv
	vvp build/test | tee build/simulation.log
	grep -q 'PASS functional=' build/simulation.log
	python3 scripts/wave.py

synth: build/scanned.v
	bash scripts/map.sh

ARTIFACTS = coverage.json faults.csv patterns.csv timing.md accumulator.sta scanned.sta scan.svg scanned.v
reports: all
	mkdir -p reports
	cp $(addprefix build/,$(ARTIFACTS)) reports/

check: all
	for f in coverage.json faults.csv patterns.csv scan.svg timing.md; do diff -u reports/$$f build/$$f; done

clean:
	rm -rf build
