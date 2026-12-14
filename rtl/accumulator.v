// Eight-bit command accumulator. All arithmetic wraps modulo 256.
module accumulator(input clk, input rst, input [1:0] op,
                   input [3:0] data, output reg [7:0] q);
    wire [7:0] operand = {4'b0, data};
    always @(posedge clk) begin
        if (rst) q <= 0;
        else case (op)
            0: q <= operand;
            1: q <= q + operand;
            2: q <= {q[6:0],q[7]} ^ operand;
            3: q <= q;
            default: q <= 0;
        endcase
    end
endmodule
