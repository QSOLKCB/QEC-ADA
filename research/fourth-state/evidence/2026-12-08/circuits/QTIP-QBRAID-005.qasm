OPENQASM 3.0;
include "stdgates.inc";

qubit[3] q;
bit[3] c;

h q[2];
cz q[2], q[1];
cp(-pi/2) q[2], q[0];
cx q[2], q[0];
ccx q[2], q[0], q[1];
cz q[2], q[1];
cp(pi/2) q[2], q[0];
ccx q[2], q[0], q[1];
cx q[2], q[0];
s q[2];
s q[2];
s q[2];
h q[2];
c[0] = measure q[0];
c[1] = measure q[1];
c[2] = measure q[2];
