# SPDX-License-Identifier: MPL-2.0
"""Frozen QADA-401 ideal-syndrome CSS fixture construction."""
import sys
from .interface import loaded_source
from .models import css, inventory, toric
LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)


def binary_toric(period):
    n=2*period**2
    def site(i,j,k):
        return 2*((i%period)*period+j%period)+k
    hx,hz=[],[]
    for i in range(period):
        for j in range(period):
            x,z=[0]*n,[0]*n
            for k in (site(i,j,0),site(i-1,j,0),site(i,j,1),site(i,j-1,1)):
                x[k]=1
            for k in (site(i,j,0),site(i,j+1,0),site(i,j,1),site(i+1,j,1)):
                z[k]=1
            hx.append(x)
            hz.append(z)
    return css(f"binary-toric{period}{period}",2,hx,hz)


def models():
    old=inventory()
    return (old[3],old[4],css("css3-4",3,((1,1,1,1),),((1,2,1,2),)),
            toric(2,2),toric(3,3),toric(6,6),binary_toric(4),binary_toric(8))
