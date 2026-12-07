#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Check that batch workers differ only in bounded request framing."""
from pathlib import Path
import hashlib
import sys

# Bind loaded code to actual bytes, not a potentially stale cached module.
_loaded=Path(__file__).read_bytes()
_code=sys._getframe().f_code
if compile(_loaded,_code.co_filename,"exec",dont_inherit=True,
           optimize=sys.flags.optimize)!=_code:
    raise RuntimeError("loaded tooling source mismatch")
LOADED_SHA=hashlib.sha256(_loaded).hexdigest()
del _loaded,_code

ROOT=Path(__file__).resolve().parents[1]
SPECS=(("bp","QEC_BP_CLI",5,"dbd3e9bb64d18216ba3d2c12870b4ae5f66e3bf1"),
       ("joint","QEC_Joint_CLI",4,"49580f5fefceb51d5a93a2c55888d2fae77c0f81"))


def require(ok,message):
    if not ok:
        raise ValueError(message)


def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()


def generate(kind,name,argc,source):
    path=f"dec/qec_{kind}_cli.adb"
    start=f"procedure {name} is\n"
    end=f"end {name};\n"
    eof="   if not End_Of_File then\n      raise Constraint_Error;\n   end if;\n"
    arg=f"   if Argument_Count /= {argc} then\n      raise Constraint_Error;\n   end if;\n"
    require(source.count(start)==source.count(eof)==source.count(arg)==1
            and source.endswith(end) and source.count("\nexception\n")==1,
            "worker transform anchor mismatch")
    body=source.split(start,1)[1].split("\nexception\n",1)[0]
    body=body.replace(arg,"",1).replace(eof,"",1)
    body="\n".join("   "+line if line else line for line in body.split("\n"))
    batch=name.replace("CLI","Batch")
    return f"""-- SPDX-License-Identifier: MPL-2.0
-- Generated from frozen {path}; verify with qada_opt_workers.py.
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Text_IO; use Ada.Text_IO;
procedure {batch} is
   procedure Run_One is
{body}
   end Run_One;
   Count : Natural := 0;
begin
   if Argument_Count /= {argc+1} or else Argument ({argc+1})'Length not in 1 .. 2 then
      raise Constraint_Error;
   end if;
   for C of Argument ({argc+1}) loop
      if C not in '0' .. '9' then
         raise Constraint_Error;
      end if;
      Count := 10 * Count + Character'Pos (C) - Character'Pos ('0');
   end loop;
   if Count not in 1 .. 64 then
      raise Constraint_Error;
   end if;
   for I in 1 .. Count loop
      Run_One;
   end loop;
   if not End_Of_File then
      raise Constraint_Error;
   end if;
exception
   when Constraint_Error | End_Error =>
      Put_Line (Standard_Error, "invalid bounded batch request");
      Set_Exit_Status (Failure);
end {batch};
"""


def verify():
    for kind,name,argc,expected in SPECS:
        raw=(ROOT/f"dec/qec_{kind}_cli.adb").read_bytes()
        require(blob(raw)==expected,"frozen native source changed")
        actual=(ROOT/f"dec/qec_{kind}_batch.adb").read_bytes()
        require(actual==generate(kind,name,argc,raw.decode("ascii")).encode("ascii"),
                "batch worker diverges from frozen kernel")


if __name__=="__main__":
    verify()
    print("PASS exact bounded worker derivation")
