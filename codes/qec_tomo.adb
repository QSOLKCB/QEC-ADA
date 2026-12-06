-- SPDX-License-Identifier: MPL-2.0
package body QEC_Tomo is
   subtype Digit_Index is Natural range 0 .. 8;
   type Trit_Row is array (Digit_Index) of P.Trit;
   type Field_Digits is array (Natural range 0 .. 3) of P.Trit;
   type Columns is array (Method, Channel) of Trit_Row;

   function Expand (A : Field_Element) return Field_Digits is
      R : Field_Digits;
      N : Natural := A;
   begin
      for I in R'Range loop
         R (I) := N mod 3;
         N := N / 3;
      end loop;
      return R;
   end Expand;

   function Field_Multiply (A, B : Field_Element) return Field_Element is
      X : constant Field_Digits := Expand (A);
      Y : constant Field_Digits := Expand (B);
      type Polynomial is array (Natural range 0 .. 6) of Integer;
      C : Polynomial := (others => 0);
      V : Integer := 0;
   begin
      for I in X'Range loop
         for J in Y'Range loop
            C (I + J) := (C (I + J) + X (I) * Y (J)) mod 3;
         end loop;
      end loop;
      -- x^4 = -x-2 = 2x+1 over GF(3).
      for K in reverse 4 .. 6 loop
         C (K - 4) := (C (K - 4) + C (K)) mod 3;
         C (K - 3) := (C (K - 3) + 2 * C (K)) mod 3;
      end loop;
      for K in reverse 0 .. 3 loop
         V := 3 * V + C (K);
      end loop;
      return Field_Element (V);
   end Field_Multiply;

   function Width (M : Method) return Positive is
     (case M is when Scalar => 1, when Positional | Bucket => 5,
      when Combined | Quadratic => 9);

   function Prepare return Columns is
      R : Columns := (others => (others => (others => 0)));
   begin
      for I in Channel loop
         R (Scalar, I) (0) := 1;
         R (Positional, I) (0) := 1;
         R (Combined, I) (0) := 1;
         R (Quadratic, I) (0) := 1;
         R (Bucket, I) (I mod 5) := 1;
         if I mod 5 < 4 then
            R (Combined, I) (5 + I mod 5) := 1;
         end if;
         declare
            A : constant Field_Digits := Expand (I);
            B : constant Field_Digits := Expand (Field_Multiply (I, I));
         begin
            for K in A'Range loop
               R (Positional, I) (K + 1) := A (K);
               R (Combined, I) (K + 1) := A (K);
               R (Quadratic, I) (K + 1) := A (K);
               R (Quadratic, I) (K + 5) := B (K);
            end loop;
         end;
      end loop;
      return R;
   end Prepare;

   Table : constant Columns := Prepare;

   procedure Add (S : in out Trit_Row; I : Channel; D : P.Trit; M : Method) is
   begin
      for R in 0 .. Width (M) - 1 loop
         S (R) := P.Accumulate (S (R), Table (M, I) (R), D);
      end loop;
   end Add;

   function Pack (S : Trit_Row; M : Method) return Key is
      V : Key := 0;
   begin
      for R in reverse 0 .. Width (M) - 1 loop
         V := P.Append (V, S (R));
      end loop;
      return V;
   end Pack;

   function Signature (X : Vector; M : Method) return Key is
      S : Trit_Row := (others => 0);
   begin
      for I in Channel loop
         if X (I) /= 0 then
            Add (S, I, X (I), M);
         end if;
      end loop;
      return Pack (S, M);
   end Signature;

   function Sparse (F : Fault_List; M : Method) return Key is
      S : Trit_Row := (others => 0);
   begin
      if F'Length > 3 then
         raise Constraint_Error with "bounded sparse probe";
      end if;
      for Item of F loop
         Add (S, Item.I, Item.D, M);
      end loop;
      return Pack (S, M);
   end Sparse;
end QEC_Tomo;
