-- SPDX-License-Identifier: MPL-2.0
package body QEC_Binary_CSS is
   function Dot (A, B : Vector) return Bit is
      R : Bit := 0;
   begin
      for J in A'Range loop
         R := (R + A (J) * B (J)) mod 2;
      end loop;
      return R;
   end Dot;

   function Row (A : Matrix; I : Positive) return Vector is
      V : Vector (A'Range (2));
   begin
      for J in V'Range loop
         V (J) := A (I, J);
      end loop;
      return V;
   end Row;

   function Rank (A : Matrix) return Natural is
      M : Matrix := A;
      R : Natural := 0;
      Pivot : Natural;
      T : Bit;
   begin
      for J in M'Range (2) loop
         exit when R = M'Length (1);
         Pivot := 0;
         for I in R + 1 .. M'Last (1) loop
            if M (I, J) = 1 then
               Pivot := I;
               exit;
            end if;
         end loop;
         if Pivot /= 0 then
            R := R + 1;
            for K in M'Range (2) loop
               T := M (R, K);
               M (R, K) := M (Pivot, K);
               M (Pivot, K) := T;
            end loop;
            for I in R + 1 .. M'Last (1) loop
               if M (I, J) = 1 then
                  for K in M'Range (2) loop
                     M (I, K) := (M (I, K) + M (R, K)) mod 2;
                  end loop;
               end if;
            end loop;
         end if;
      end loop;
      return R;
   end Rank;

   function Member (A : Matrix; V : Vector) return Boolean is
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
   end Member;

   function Classify (HX, HZ : Matrix; X, Z : Vector) return Outcome is
   begin
      if X'First /= 1 or else Z'First /= 1
        or else X'Length not in 1 .. Max_Width or else Z'Length /= X'Length
        or else HX'First (1) /= 1 or else HZ'First (1) /= 1
        or else HX'First (2) /= 1 or else HZ'First (2) /= 1
        or else HX'Length (1) not in 1 .. Max_Width
        or else HZ'Length (1) not in 1 .. Max_Width
        or else HX'Length (2) /= X'Length or else HZ'Length (2) /= X'Length
      then
         raise Constraint_Error with "invalid binary CSS dimensions";
      end if;
      for I in HX'Range (1) loop
         for J in HZ'Range (1) loop
            if Dot (Row (HX, I), Row (HZ, J)) /= 0 then
               raise Constraint_Error with "noncommuting binary CSS checks";
            end if;
         end loop;
      end loop;
      for I in HZ'Range (1) loop
         if Dot (Row (HZ, I), X) /= 0 then
            return Detected_Unresolved;
         end if;
      end loop;
      for I in HX'Range (1) loop
         if Dot (Row (HX, I), Z) /= 0 then
            return Detected_Unresolved;
         end if;
      end loop;
      if Member (HX, X) and then Member (HZ, Z) then
         return Stabilizer_Equivalent_Success;
      end if;
      return Nontrivial_Logical;
   end Classify;
end QEC_Binary_CSS;
