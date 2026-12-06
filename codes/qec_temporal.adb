-- SPDX-License-Identifier: MPL-2.0
package body QEC_Temporal is
   use type Observations;
   function Observe (X : T.Vector) return Observations is
      V : T.Vector := X;
      R : Observations;
      Last : T.P.Trit;
   begin
      for F in Frame loop
         R (F) := T.Signature (V, T.Quadratic);
         Last := V (63);
         for I in reverse 1 .. 63 loop
            V (I) := V (I - 1);
         end loop;
         V (0) := Last;
      end loop;
      return R;
   end Observe;

   function Prepare return Plan is
      type Matrix is array (Row, Natural range 0 .. 225) of T.P.Trit;
      A : Matrix := [others => [others => 0]];
      P : Plan (True);
      Pivot : Natural;
      Temp, Factor : T.P.Trit;
   begin
      for I in T.Channel loop
         declare
            X : T.Vector := [others => 0];
            O : Observations;
            K : T.Key;
         begin
            X (I) := 1;
            O := Observe (X);
            for F in Frame loop
               K := O (F);
               for J in 0 .. 8 loop
                  A (9 * F + J, I) := K mod 3;
                  K := K / 3;
               end loop;
            end loop;
         end;
      end loop;
      for R in Row loop
         A (R, 64 + R) := 1;
      end loop;
      for I in T.Channel loop
         Pivot := I;
         while Pivot <= Row'Last and then A (Pivot, I) = 0 loop
            Pivot := Pivot + 1;
         end loop;
         if Pivot > Row'Last then
            raise Program_Error with "rank deficient observation plan";
         end if;
         for J in 0 .. 225 loop
            Temp := A (I, J);
            A (I, J) := A (Pivot, J);
            A (Pivot, J) := Temp;
         end loop;
         Factor := A (I, I);
         for J in 0 .. 225 loop
            A (I, J) := (A (I, J) * Factor) mod 3;
         end loop;
         for R in Row loop
            if R /= I then
               Factor := A (R, I);
               for J in 0 .. 225 loop
                  A (R, J) := (Integer (A (R, J)) - Factor * A (I, J)) mod 3;
               end loop;
            end if;
         end loop;
      end loop;
      for I in T.Channel loop
         for R in Row loop
            P.Coefficients (I, R) := A (I, 64 + R);
         end loop;
      end loop;
      return P;
   end Prepare;

   procedure Reconstruct (P : Plan; O : Observations; X : out T.Vector;
                          Consistent : out Boolean) is
      type Readouts is array (Row) of T.P.Trit;
      V : Readouts;
      K : T.Key;
      S : T.P.Trit;
   begin
      if not P.Ready then
         raise Program_Error;
      end if;
      for F in Frame loop
         K := O (F);
         for J in 0 .. 8 loop
            V (9 * F + J) := K mod 3;
            K := K / 3;
         end loop;
      end loop;
      for I in T.Channel loop
         S := 0;
         for R in Row loop
            S := T.P.Accumulate (S, P.Coefficients (I, R), V (R));
         end loop;
         X (I) := S;
      end loop;
      Consistent := Observe (X) = O;
      if not Consistent then
         X := [others => 0];
      end if;
   end Reconstruct;
end QEC_Temporal;
