-- SPDX-License-Identifier: MPL-2.0
package body QEC_Dixon_OPT is
   function Prepare return Plan is
      P : Plan (True);
   begin
      for I in D.Channel loop
         for J in D.Channel loop
            P.Products (I, J) := D.Basis_Product (I, J);
         end loop;
      end loop;
      return P;
   end Prepare;

   function Multiply (P : Plan; X, Y : D.Element) return D.Element is
      type Index_List is array (Positive range 1 .. 64) of D.Channel;
      A, B : Index_List := [others => 0];
      NA, NB : Natural := 0;
      type Wide is array (D.Channel) of Long_Long_Integer;
      Acc : Wide := [others => 0];
      R : D.Element;
   begin
      if not P.Ready then
         raise Program_Error;
      end if;
      for I in D.Channel loop
         if X (I) /= 0 then
            NA := NA + 1;
            A (NA) := I;
         end if;
         if Y (I) /= 0 then
            NB := NB + 1;
            B (NB) := I;
         end if;
      end loop;
      for I in 1 .. NA loop
         for J in 1 .. NB loop
            declare
               K : constant D.Signed_Basis := P.Products (A (I), B (J));
            begin
               Acc (K.Index) := Acc (K.Index) + D.P.Term (X (A (I)), Y (B (J)), K.Negative);
            end;
         end loop;
      end loop;
      for I in D.Channel loop
         R (I) := D.Coefficient (Acc (I));
      end loop;
      return R;
   end Multiply;
end QEC_Dixon_OPT;
