-- SPDX-License-Identifier: MPL-2.0
with QEC_GF3; use type QEC_GF3.Trit;
with QEC_Proof_Kernel;
package body QEC_Linear_GF3 is
   procedure Validate (A : Matrix) is
   begin
      if A'First (1) /= 1 or else A'First (2) /= 1
        or else A'Length (1) > Max_Width + 1
        or else A'Length (2) not in 1 .. Max_Width
      then
         raise Constraint_Error with "matrix bounds";
      end if;
   end Validate;

   function Rank (A : Matrix) return Natural is
      M : Matrix (A'Range (1), A'Range (2)) := A;
      R : Natural := 0;
      Pivot : Natural;
      Temp, Factor : Trit;
   begin
      Validate (A);
      for C in M'Range (2) loop
         exit when R = M'Length (1);
         Pivot := 0;
         for I in R + 1 .. M'Last (1) loop
            if M (I, C) /= 0 then
               Pivot := I;
               exit;
            end if;
         end loop;
         if Pivot /= 0 then
            R := R + 1;
            for J in M'Range (2) loop
               Temp := M (R, J);
               M (R, J) := M (Pivot, J);
               M (Pivot, J) := Temp;
            end loop;
            -- The nonzero inverse equals itself in GF(3).
            Factor := M (R, C);
            for J in M'Range (2) loop
               M (R, J) := Trit (QEC_Proof_Kernel.Scale
                 (Integer (M (R, J)), Integer (Factor)));
            end loop;
            for I in R + 1 .. M'Last (1) loop
               Factor := M (I, C);
               for J in M'Range (2) loop
                  M (I, J) := Trit (QEC_Proof_Kernel.Eliminate
                    (Integer (M (I, J)), Integer (Factor), Integer (M (R, J))));
               end loop;
            end loop;
         end if;
      end loop;
      return R;
   end Rank;

   function In_Row_Space (A : Matrix; V : Vector) return Boolean is
   begin
      Validate (A);
      if A'Length (1) > Max_Width or else V'First /= 1
        or else V'Length /= A'Length (2)
      then
         raise Constraint_Error with "row-space bounds";
      end if;
      declare
         Aug : Matrix (1 .. A'Length (1) + 1, A'Range (2));
      begin
         for I in A'Range (1) loop
            for J in A'Range (2) loop
               Aug (I, J) := A (I, J);
            end loop;
         end loop;
         for J in V'Range loop
            Aug (Aug'Last (1), J) := V (J);
         end loop;
         return Rank (A) = Rank (Aug);
      end;
   end In_Row_Space;
end QEC_Linear_GF3;
