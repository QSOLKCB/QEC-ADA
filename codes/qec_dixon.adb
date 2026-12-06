-- SPDX-License-Identifier: MPL-2.0
package body QEC_Dixon is
   type Index_Triple is array (Positive range 1 .. 3) of P.O_Index;
   type Cycles is array (Positive range <>) of Index_Triple;
   -- Oriented Fano lines for the declared (p,q)(r,s) convention.
   Lines : constant Cycles :=
     ((1, 2, 3), (1, 4, 5), (1, 7, 6), (2, 4, 6),
      (2, 5, 7), (3, 4, 7), (3, 6, 5));
   function O_Product (I, J : P.O_Index) return Signed_Basis is
   begin
      if I = 0 or J = 0 then
         return (I + J, False);
      elsif I = J then
         return (0, True);
      end if;
      for L of Lines loop
         for K in 1 .. 3 loop
            declare
               A : constant P.O_Index := L (K);
               B : constant P.O_Index := L (K mod 3 + 1);
               C : constant P.O_Index := L ((K + 1) mod 3 + 1);
            begin
               if I = A and J = B then
                  return (C, False);
               elsif I = B and J = A then
                  return (C, True);
               end if;
            end;
         end loop;
      end loop;
      raise Program_Error with "incomplete basis convention";
   end O_Product;

   function Basis (I : Channel) return Element is
      X : Element := (others => 0);
   begin
      X (I) := 1;
      return X;
   end Basis;

   function Basis_Product (I, J : Channel) return Signed_Basis is
      H : constant Signed_Basis := O_Product ((I / 8) mod 4, (J / 8) mod 4);
      O : constant Signed_Basis := O_Product (I mod 8, J mod 8);
   begin
      return (P.Encode ((I / 32 + J / 32) mod 2, H.Index, O.Index),
              ((I >= 32 and J >= 32) xor H.Negative) xor O.Negative);
   end Basis_Product;

   function Multiply (X, Y : Element) return Element is
      type Wide_Vector is array (Channel) of Long_Long_Integer;
      Acc : Wide_Vector := (others => 0);
      Result : Element;
   begin
      -- For each output channel there are exactly 64 signed terms.
      -- Even the conservative 4096 * 10^12 bound fits Long_Long_Integer.
      -- Narrow only after cancellation, never saturate or wrap.
      for I in Channel loop
         if X (I) /= 0 then
            for J in Channel loop
               if Y (J) /= 0 then
                  declare
                     B : constant Signed_Basis := Basis_Product (I, J);
                  begin
                     Acc (B.Index) := Acc (B.Index) +
                       P.Term (X (I), Y (J), B.Negative);
                  end;
               end if;
            end loop;
         end if;
      end loop;
      for K in Channel loop
         Result (K) := Coefficient (Acc (K));
      end loop;
      return Result;
   end Multiply;

   function Conjugate (X : Element) return Element is
      Y : Element;
   begin
      for I in Channel loop
         Y (I) := (if (I >= 32) xor (((I / 8) mod 4 /= 0) xor
                         (I mod 8 /= 0)) then -X (I) else X (I));
      end loop;
      return Y;
   end Conjugate;

   function Complex_Conjugate (X : Element) return Element is
      Y : Element;
   begin
      for I in Channel loop
         Y (I) := (if I >= 32 then -X (I) else X (I));
      end loop;
      return Y;
   end Complex_Conjugate;

   function Rotate (X : Element) return Element is
      Y : Element;
   begin
      for I in Channel loop
         Y (I) := (if I < 32 then -X (P.Partner (I)) else X (P.Partner (I)));
      end loop;
      return Y;
   end Rotate;

   function Swap_Halves (X : Element) return Element is
      Y : Element;
   begin
      for I in Channel loop
         Y (I) := X (P.Partner (I));
      end loop;
      return Y;
   end Swap_Halves;

   function Sigma (X : Element) return Element is
      type Permutation is array (P.O_Index) of P.O_Index;
      Map : constant Permutation := (0, 3, 1, 2, 5, 6, 4, 7);
      Y : Element := (others => 0);
   begin
      for I in Channel loop
         Y (I - I mod 8 + Map (I mod 8)) :=
           (if I mod 8 in 1 .. 2 then -X (I) else X (I));
      end loop;
      return Y;
   end Sigma;

   function Project4 (X : Element; Left_Neg, Right_Neg : Boolean) return Element is
      -- u = i tensor 1 tensor e7. Left/right multiplication commute
      -- on this carrier; apply the scaled projector (1+lL)(1+rR).
      Y, Z, Result : Element;
   begin
      Z := Multiply (X, Basis (39));
      for I in Channel loop
         Y (I) := X (I) + (if Right_Neg then -Z (I) else Z (I));
      end loop;
      Z := Multiply (Basis (39), Y);
      for I in Channel loop
         Result (I) := Y (I) + (if Left_Neg then -Z (I) else Z (I));
      end loop;
      return Result;
   end Project4;

   function Bit (I : Channel) return Mask is (2 ** I);

   function Support (X : Element) return Mask is
      M : Mask := 0;
   begin
      for I in Channel loop
         if X (I) /= 0 then
            M := M or Bit (I);
         end if;
      end loop;
      return M;
   end Support;

   function Popcount (M : Mask) return Natural is
      N : Natural := 0;
   begin
      for I in Channel loop
         if (M and Bit (I)) /= 0 then
            N := N + 1;
         end if;
      end loop;
      return N;
   end Popcount;

   function Partner_Mask (M : Mask) return Mask is
     ((M mod 2 ** 32) * 2 ** 32 or M / 2 ** 32);

   function Syndrome (X : Trit_Vector) return Signature is
      S : Signature := (others => 0);
   begin
      for I in Channel loop
         for R in P.Check_Index loop
            S (R) := P.Add_Term (S (R), X (I), P.Column (I, R));
         end loop;
      end loop;
      return S;
   end Syndrome;

   function Bucket_Signature (X : Trit_Vector) return Signature is
      S : Signature := (others => 0);
   begin
      for I in Channel loop
         S (I mod 5) := P.Add_Term (S (I mod 5), X (I), 1);
      end loop;
      return S;
   end Bucket_Signature;

   function Observe (X : Element) return Moments is
      M : Moments := (others => 0);
   begin
      for I in Channel loop
         M.Sum := M.Sum + X (I);
         M.Weighted := M.Weighted + Long_Long_Integer (I + 1) * X (I);
         M.Norm2 := M.Norm2 + X (I) * X (I);
         M.Trace2 := M.Trace2 + X (I) * X (8 * (I mod 8) + I / 8);
         if I / 8 = I mod 8 then
            M.Trace := M.Trace + X (I);
         end if;
      end loop;
      return M;
   end Observe;
end QEC_Dixon;
