# SPDX-License-Identifier: MPL-2.0
"""Independent exact integer reference. No donor code or native table import."""
from functools import lru_cache


def cd_basis(level, a, b):
    # Recursive Cayley-Dickson pair product: (p*r - conj(s)*q,
    # s*p + q*conj(r)). This is independent of the native oriented lines.
    if level == 0:
        return 0, 1
    h = 2**(level-1)
    i, j = a % h, b % h
    if a < h and b < h:
        return cd_basis(level-1, i, j)
    if a < h:
        k, s = cd_basis(level-1, j, i)
        return k+h, s
    if b < h:
        k, s = cd_basis(level-1, i, j)
        return k+h, s if j == 0 else -s
    k, s = cd_basis(level-1, j, i)
    return k, -s if j == 0 else s


@lru_cache(maxsize=4096)
def basis_product(i, j):
    a, b = divmod(i, 32)
    c, d = divmod(j, 32)
    q, o = divmod(b, 8)
    r, p = divmod(d, 8)
    h, hs = cd_basis(2, q, r)
    k, os = cd_basis(3, o, p)
    return 32*((a+c) % 2)+8*h+k, (-1 if a and c else 1)*hs*os


def basis(i, sign=1):
    v = [0]*64
    v[i] = sign
    return v


def add(x, y):
    return [a+b for a,b in zip(x,y)]


def mul(x, y):
    z = [0]*64
    for i,a in enumerate(x):
        if a:
            for j,b in enumerate(y):
                if b:
                    k,s = basis_product(i,j)
                    z[k] += s*a*b
    return z


def project(x, l, r):
    u = basis(39)
    y = add(x, [r*v for v in mul(x,u)])
    return add(y, [l*v for v in mul(u,y)])


def signatures(x):
    # Construct check columns from base-three strings via repeated divmod.
    s = [sum(x) % 3, 0, 0, 0, 0]
    for k,v in enumerate(x):
        i = k
        for j in range(1,5):
            i,d = divmod(i,3)
            s[j] = (s[j]+d*v)%3
    b = [sum(x[i::5])%3 for i in range(5)]
    return tuple(s),tuple(b)


def observe(x):
    m = [x[i:i+8] for i in range(0,64,8)]
    return (sum(x),sum((i+1)*v for i,v in enumerate(x)),
            sum(v*v for v in x),sum(m[i][i] for i in range(8)),
            sum(sum(a*b for a,b in zip(m[i],col)) for i,col in
                enumerate(zip(*m))))
