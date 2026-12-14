`timescale 1ns/1ps
module test;
    reg clk=0, se=0, rst=0;
    reg [1:0] si, op;
    reg [3:0] data;
    wire [7:0] q, ref_q;
    wire [1:0] so;
    accumulator reference(clk,rst,op,data,ref_q);
    scanned dut(clk,rst,se,si,op,data,q,so);
    `include "inject.svh"
    reg [22:0] pattern [0:NP-1];
    reg predicted [0:NF*NP-1];
    reg [7:0] result, gold;
    integer i,j,k,detected,flag;
    task tick;
        begin #4; clk=1; #5; clk=0; #1; end
    endtask
    task load_state(input [7:0] state_in);
        integer b;
        begin
            se=1;
            for(b=3;b>=0;b=b-1) begin
                si={state_in[b+4],state_in[b]};
                tick();
            end
            if(q!==state_in) $fatal(1,"scan load");
        end
    endtask
    task run(input [22:0] vec,input integer fault);
        integer b;
        begin
            {rst,op,data}=vec[22:16];
            load_state(vec[15:8]);
            se=0; si=0;
            if(fault>=0) inject(fault,1);
            tick();
            if(fault>=0) inject(fault,0);
            se=1;
            for(b=3;b>=0;b=b-1) begin
                {result[b+4],result[b]}=so;
                tick();
            end
            if (^result===1'bx) $fatal(1,"unknown scan response");
        end
    endtask
    function automatic [7:0] model(input [14:0] v);
        reg [7:0] a;
        begin
            a=v[7:0];
            case(v[13:12])
                0: model={4'b0,v[11:8]};
                1: model=a+v[11:8];
                2: model={a[6:0],a[7]} ^ {4'b0,v[11:8]};
                3: model=a;
            endcase
            if(v[14]) model=0;
        end
    endfunction
    initial begin
        $readmemh("build/patterns.hex",pattern);
        $readmemh("build/expected.hex",predicted);
        $dumpfile("build/scan.vcd");
        $dumpvars(1,test);
        for(j=0;j<NP;j=j+1) begin
            run(pattern[j],-1);
            if(result!==pattern[j][7:0]) $fatal(1,"good response %d",j);
        end
        $dumpoff;
        // Functional lockstep from synchronous reset.
        se=0; rst=1; tick();
        if(q!==0 || ref_q!==0) $fatal(1,"reset");
        for(i=0;i<1024;i=i+1) begin
            {rst,op,data}={i%97==0,i[5:0]};
            gold=model({rst,op,data,q}); tick();
            if(q!==gold || ref_q!==gold) $fatal(1,"functional %d",i);
        end
        // Exhaust all state/input pairs, including capture with reset asserted.
        for(i=0;i<32768;i=i+1) begin
            {rst,op,data}=i[14:8];
            load_state(i[7:0]); se=0; tick();
            if(q!==model(i[14:0])) $fatal(1,"capture %h",i);
        end
        detected=0;
        for(i=0;i<NF;i=i+1) begin
            flag=0;
            for(j=0;j<NP;j=j+1) begin
                run(pattern[j],i);
                if((result!=pattern[j][7:0])!==predicted[i*NP+j])
                    $fatal(1,"mismatch fault %d vector %d",i,j);
                if(result!=pattern[j][7:0]) flag=1;
            end
            if(flag) detected=detected+1;
            else begin
                inject(i,1);
                for(k=0;k<32768;k=k+1) begin
                    {rst,op,data}=k[14:8];
                    load_state(k[7:0]); se=0; tick();
                    if(q!==model(k[14:0])) $fatal(1,"missed fault %d",i);
                end
                inject(i,0);
            end
        end
        $display("PASS functional=1024 exhaustive=32768 patterns=%0d detected=%0d/%0d exhaustive_undetected=%0d",NP,detected,NF,NF-detected);
        $finish;
    end
endmodule
