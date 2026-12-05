-- SPDX-License-Identifier: MPL-2.0
with Ada.Text_IO; use Ada.Text_IO;
with QEC_Proof_Kernel; use QEC_Proof_Kernel;
procedure QEC_Proof_Probe is
   Count : Natural := 0;
   procedure Check (OK : Boolean) is
   begin
      if not OK then
         raise Program_Error with "QADA-103 primitive mismatch";
      end if;
      Count := Count + 1;
   end Check;
begin
   for A in Digit loop
      Check (Negate (A) = (-A) mod 3);
      for B in Digit loop
         Check (Add (A, B) = (A+B) mod 3);
         for C in Digit loop
            Check (Eliminate (A, B, C) = (A-B*C) mod 3);
            Check ((Eliminate (A, B, C)+B*C) mod 3 = A);
            for D in Digit loop
               declare
                  P : constant Pair := Contribution (A, B, C, D);
               begin
                  Check (P.SX = (A*D) mod 3 and then P.SZ = (-B*C) mod 3);
                  Check (Bound_To_Check (A, B, C, D, P));
                  Check (not Bound_To_Check
                    (A, B, C, D, (SX => (P.SX+1) mod 3, SZ => P.SZ)));
                  Check (not Bound_To_Check
                    (A, B, C, D, (SX => P.SX, SZ => (P.SZ+1) mod 3)));
               end;
            end loop;
         end loop;
      end loop;
      for P in Nonzero loop
         Check (Scale (A, P) = (A*P) mod 3);
         Check (Scale (Scale (A, P), P) = A);
      end loop;
   end loop;
   for J in Toric_Site loop
      for X in Digit loop
         for Z in Digit loop
            if X /= 0 or else Z /= 0 then
               Check (Slot (J, X, Z) = 1 + 8*(J-1) + 3*X + Z);
            end if;
         end loop;
      end loop;
   end loop;
   for LX in Period loop
      for LY in Period loop
         for I in Coordinate loop
            for J in Coordinate loop
               Check (Cell (LX, LY, I, J) = (I mod LX)*LY + (J mod LY)+1);
               for N in Species_Count loop
                  for S in 0 .. N-1 loop
                     Check (Site (LX, LY, N, I, J, S) =
                       ((I mod LX)*LY + J mod LY)*N + S + 1);
                  end loop;
               end loop;
            end loop;
         end loop;
      end loop;
   end loop;
   for A in Boolean loop
      for B in Boolean loop
         for C in Boolean loop
            Check (May_Return (A, B, C) = (A and B and not C));
         end loop;
      end loop;
   end loop;
   Put_Line ("PASS QADA-103 production primitive checks:" & Natural'Image (Count));
end QEC_Proof_Probe;
