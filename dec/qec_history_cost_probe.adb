-- SPDX-License-Identifier: MPL-2.0
with Ada.Text_IO; use Ada.Text_IO;
with QEC_History_Cost; use QEC_History_Cost;

procedure QEC_History_Cost_Probe is
begin
   for P in 2 .. 3 loop
      for A in 0 .. P * P - 1 loop
         Put_Line ("S" & Integer'Image (P) & Integer'Image (A) &
                   Natural'Image (Single_Cost (A)));
         for B in 0 .. P * P - 1 loop
            Put_Line ("P" & Integer'Image (P) & Integer'Image (A) &
                      Integer'Image (B) & Natural'Image (Pair_Cost (A, B)));
         end loop;
      end loop;
      for A in 0 .. P - 1 loop
         Put_Line ("R" & Integer'Image (P) & Integer'Image (A) &
                   Natural'Image (Readout_Cost (A)));
      end loop;
   end loop;
end QEC_History_Cost_Probe;
