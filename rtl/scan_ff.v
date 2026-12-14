module scan_ff(input clk, input se, input si, input d, output reg q);
    always @(posedge clk) q <= se ? si : d;
endmodule
