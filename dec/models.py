# SPDX-License-Identifier: MPL-2.0
"""Declared small-code fixtures and periodic GF(3) row-gather construction."""
from .interface import Code, require, loaded_source
import sys

LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)


def fixed(name="fixed5"):
    rows=[]
    for shift in range(4):
        x,z=[0]*5,[0]*5
        for i in (0,3):
            x[(i+shift)%5]=1
        for i in (1,2):
            z[(i+shift)%5]=1
        rows.append(tuple(x+z))
    return Code(name,3,5,tuple(rows))


def css(name,p,hx,hz):
    n=len(hx[0])
    zero=(0,)*n
    return Code(name,p,n,tuple(tuple(r)+zero for r in hx)+
                tuple(zero+tuple(r) for r in hz))


def toric(lx,ly):
    require(type(lx) is int and type(ly) is int and 2<=lx<=6 and 2<=ly<=6,
            "invalid toric periods")
    n=2*lx*ly
    hx,hz=[],[]
    def index(i,j,k):
        return 2*((i%lx)*ly+j%ly)+k
    for i in range(lx):
        for j in range(ly):
            x,z=[0]*n,[0]*n
            for pos,value in ((index(i,j,0),2),(index(i-1,j,0),1),
                              (index(i,j,1),2),(index(i,j-1,1),1)):
                x[pos]=value
            for pos,value in ((index(i,j,0),1),(index(i,j+1,0),2),
                              (index(i,j,1),2),(index(i+1,j,1),1)):
                z[pos]=value
            hx.append(x)
            hz.append(z)
    return css(f"toric{lx}{ly}",3,hx,hz)


def inventory():
    steane=tuple(tuple(map(int,row)) for row in ("1111000","1100110","1010101"))
    return (fixed(),fixed("config-fixed5"),
            Code("config-ambiguous2",3,2,((0,0,1,1),)),
            css("css4",2,((1,1,1,1),),((1,1,1,1),)),
            css("steane7",2,steane,steane),toric(2,2),toric(2,3),toric(3,3))
