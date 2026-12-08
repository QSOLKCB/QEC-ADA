-- SPDX-License-Identifier: MPL-2.0
package body Qec_Four_State with SPARK_Mode is
   function Add (A, B : GF4) return GF4 is
     (GF4'Val (Natural (Word (GF4'Pos (A)) xor Word (GF4'Pos (B)))));
   function Mul (A, B : GF4) return GF4 is
      -- Reduce the binary polynomial product modulo t**2+t+1.
      X : constant Word := Word (GF4'Pos (A));
      Y : constant Word := Word (GF4'Pos (B));
      L : constant Word := (X and 1) and (Y and 1);
      H : constant Word := (X / 2) and (Y / 2);
      M : constant Word := ((X and 1) and (Y / 2)) xor
                           ((X / 2) and (Y and 1));
   begin
      return GF4'Val (Natural ((L xor H) or (2 * (M xor H))));
   end Mul;

   function Inv (A : GF4) return GF4 is
   begin
      if A = F0 then
         raise Constraint_Error with "zero has no field inverse";
      end if;
      return Mul (A, A);
   end Inv;
   function Trace (A : GF4) return Boolean is (A = FA or A = FAB);

   function Add (A, B : Z4) return Z4 is
     (Z4'Val ((Z4'Pos (A) + Z4'Pos (B)) mod 4));
   function Mul (A, B : Z4) return Z4 is
     (Z4'Val ((Z4'Pos (A) * Z4'Pos (B)) mod 4));
   function Inv (A : Z4) return Z4 is
   begin
      if A /= R1 and A /= R3 then
         raise Constraint_Error with "not a ring unit";
      end if;
      return A;
   end Inv;

   function Shift_Phase (P : Phase; N : Natural) return Phase is
     (Phase'Val ((Phase'Pos (P) + N mod 4) mod 4));
   function Sign_Phase (B : Boolean) return Natural is
     (if B then 2 else 0);
   function BXor (A, B : Bits) return Bits is
     (Bits'Val (Natural (Word (Bits'Pos (A)) xor Word (Bits'Pos (B)))));
   function Dot (A, B : Bits) return Boolean is
      V : constant Word := Word (Bits'Pos (A)) and Word (Bits'Pos (B));
   begin
      return V = 1 or V = 2;
   end Dot;

   function Compose (L, R : Field_Op) return Field_Op is
     (P => Shift_Phase (L.P, Phase'Pos (R.P) +
                         Sign_Phase (Trace (Mul (L.B, R.A)))),
      A => Add (L.A, R.A), B => Add (L.B, R.B));
   function Compose (L, R : Cyclic_Op) return Cyclic_Op is
     (P => Shift_Phase (L.P, Phase'Pos (R.P) + Z4'Pos (Mul (L.B, R.A))),
      A => Add (L.A, R.A), B => Add (L.B, R.B));
   function Compose (L, R : Pauli_Op) return Pauli_Op is
     (P => Shift_Phase (L.P, Phase'Pos (R.P) + Sign_Phase (Dot (L.Z, R.X))),
      X => BXor (L.X, R.X), Z => BXor (L.Z, R.Z));

   function To_Pauli (O : Field_Op) return Pauli_Op is
      H : constant Natural := Boolean'Pos (Trace (Mul (O.B, FA)));
      L : constant Natural := Boolean'Pos (Trace (O.B));
   begin
      return (O.P, Bits'Val (GF4'Pos (O.A)), Bits'Val (2 * H + L));
   end To_Pauli;
   function To_Field (O : Pauli_Op) return Field_Op is
   begin
      for B in GF4 loop
         if To_Pauli ((P => O.P, A => GF4'Val (Bits'Pos (O.X)), B => B)) = O then
            return (O.P, GF4'Val (Bits'Pos (O.X)), B);
         end if;
      end loop;
      raise Program_Error with "trace pairing not bijective";
   end To_Field;

   function Apply (O : Field_Op; J : Bits) return Action is
     (P => Shift_Phase (O.P, Sign_Phase (Trace (Mul (O.B, GF4'Val (Bits'Pos (J)))))),
      Target => Bits'Val (GF4'Pos (Add (O.A, GF4'Val (Bits'Pos (J))))));
   function Apply (O : Cyclic_Op; J : Bits) return Action is
     (P => Shift_Phase (O.P, Z4'Pos (Mul (O.B, Z4'Val (Bits'Pos (J))))),
      Target => Bits'Val (Z4'Pos (Add (O.A, Z4'Val (Bits'Pos (J))))));
   function Apply (O : Pauli_Op; J : Bits) return Action is
     (P => Shift_Phase (O.P, Sign_Phase (Dot (O.Z, J))), Target => BXor (O.X, J));

   function Get (W : Word; I : Lane) return GF4 is
     (GF4'Val (Natural ((W / (2 ** (2 * Natural (I)))) and 3)));
   function Put (W : Word; I : Lane; V : GF4) return Word is
      S : constant Word := 2 ** (2 * Natural (I));
   begin
      return (W and not (3 * S)) or (Word (GF4'Pos (V)) * S);
   end Put;
   function Packed_Add (A, B : Word) return Word is (A xor B);
   function Packed_Mul (A, B : Word) return Word is
      Mask : constant Word := 16#5555_5555_5555_5555#;
      A0 : constant Word := A and Mask;
      A1 : constant Word := (A / 2) and Mask;
      B0 : constant Word := B and Mask;
      B1 : constant Word := (B / 2) and Mask;
      H : constant Word := A1 and B1;
      C0 : constant Word := (A0 and B0) xor H;
      C1 : constant Word := (A0 and B1) xor (A1 and B0) xor H;
   begin
      return C0 or (2 * C1);
   end Packed_Mul;
end Qec_Four_State;
