set top $::env(top)
read_liberty build/typ.lib
read_verilog build/$top.mapped.v
link_design $top
create_clock -period 2.0 [get_ports clk]
set inputs [get_ports {rst data* op*}]
if {$top == "scanned"} {
    set_case_analysis 0 [get_ports se]
    set inputs [get_ports {rst data* op* se si*}]
}
set_input_delay 0.2 -clock clk $inputs
set_input_transition 0.05 $inputs
set_output_delay 0.2 -clock clk [all_outputs]
set_load 5 [all_outputs]
report_checks -path_delay max -digits 5
report_checks -from [all_registers -clock_pins] -to [all_registers -data_pins] -path_delay max -digits 5
