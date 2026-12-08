"""Offline, optional NumPy reconstruction of this frozen QIR witness only."""
import hashlib
import re
import struct
from pathlib import Path
import numpy as np

path = Path(__file__).parent / "raw" / "executed.json"
data = path.read_bytes()
if hashlib.sha256(data).hexdigest() != "082a96c0164c58cf669a785f9d5bac2d6738fe0ebd1989f7cd503a68f96d3c60":
    raise RuntimeError("unexpected QIR bytes")
identity = np.eye(8, dtype=complex)

def one(matrix, q):
    out = np.zeros((8, 8), complex)
    for j in range(8):
        for k in range(2):
            out[(j & ~(1 << q)) | (k << q), j] = matrix[k, (j >> q) & 1]
    return out

def controlled(target, controls):
    out = identity.copy()
    for j in range(8):
        if all((j >> q) & 1 for q in controls):
            out[j, j] = 0
            out[j ^ (1 << target), j] = 1
    return out

def phase(angle, qubits):
    return np.diag([np.exp(1j * angle) if all((j >> q) & 1 for q in qubits) else 1 for j in range(8)])

def rotation(angle, matrix):
    return np.cos(angle / 2) * np.eye(2) - 1j * np.sin(angle / 2) * matrix

h = np.array([[1, 1], [1, -1]]) / np.sqrt(2)
x = np.array([[0, 1], [1, 0]])
z = np.diag([1, -1])
u = identity.copy()
n = 0
measurements = 0
for line in data.decode("utf-8").splitlines():
    match = re.search(r'call void @__quantum__qis__(\w+)__body\((.*)\)', line)
    if not match:
        continue
    gate, args = match.groups()
    if gate == "mz":
        measurements += 1
        continue
    if measurements:
        raise RuntimeError("unitary after measurement")
    qs = [int(q or 0) for q in re.findall(r'%Qubit\* (?:inttoptr \(i64 (\d+) to %Qubit\*\)|null)', args)]
    if gate in ("rx", "rz"):
        angle = struct.unpack(">d", bytes.fromhex(re.search(r'0x([A-Fa-f0-9]+)', args)[1]))[0]
        g = one(rotation(angle, x if gate == "rx" else z), qs[0])
    elif gate == "h":
        g = one(h, qs[0])
    elif gate == "s":
        g = phase(np.pi / 2, qs)
    elif gate == "cz":
        g = phase(np.pi, qs)
    elif gate in ("cnot", "ccx"):
        g = controlled(qs[-1], qs[:-1])
    else:
        raise RuntimeError(f"unsupported gate: {gate}")
    u = g @ u
    n += 1
v = identity.copy()
for g in [one(h, 2), phase(np.pi, [2, 1]), phase(-np.pi/2, [2, 0]),
          controlled(0, [2]), controlled(1, [2, 0]), phase(np.pi, [2, 1]),
          phase(np.pi/2, [2, 0]), controlled(1, [2, 0]), controlled(0, [2]),
          phase(3*np.pi/2, [2]), one(h, 2)]:
    v = g @ v
p = np.vdot(v, u) / 8
if abs(p) < 1e-12:
    raise RuntimeError("no global-phase alignment")
p /= abs(p)
residual = float(np.max(np.abs(u - p*v)))
probabilities = np.abs(u[:, 0])**2
expected = np.zeros(8)
expected[4] = 1
if n != 45 or measurements != 3 or residual > 1e-12 or not np.allclose(probabilities, expected, atol=1e-12, rtol=0):
    raise RuntimeError("QIR conformance failure")
print("PASS: 45 unitary calls; max residual =", residual)
print("Basis order q2 q1 q0; probabilities:", probabilities)
