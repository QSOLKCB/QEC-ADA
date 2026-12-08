-- SPDX-License-Identifier: MPL-2.0
package Qec_Four_State with SPARK_Mode is
   -- Enumerations prevent implicit ring/field/phase substitution.
   type GF4 is (F0, F1, FA, FAB);
   type Z4 is (R0, R1, R2, R3);
   type Bits is (B00, B01, B10, B11);
   type Phase is (P0, P1, P2, P3); -- i**p
   type Word is mod 2 ** 64;
   type Lane is range 0 .. 31;

   function Add (A, B : GF4) return GF4;
   function Mul (A, B : GF4) return GF4;
   function Inv (A : GF4) return GF4
     with Pre => A /= F0, Post => Mul (A, Inv'Result) = F1;
   function Trace (A : GF4) return Boolean;

   function Add (A, B : Z4) return Z4;
   function Mul (A, B : Z4) return Z4;
   function Inv (A : Z4) return Z4
     with Pre => A = R1 or A = R3, Post => Mul (A, Inv'Result) = R1;

   type Field_Op is record
      P : Phase;
      A, B : GF4;
   end record;
   type Cyclic_Op is record
      P : Phase;
      A, B : Z4;
   end record;
   -- X mask, Z mask; high bit first in tensor basis. X precedes Z.
   type Pauli_Op is record
      P : Phase;
      X, Z : Bits;
   end record;
   type Action is record
      P : Phase;
      Target : Bits;
   end record;

   function Compose (L, R : Field_Op) return Field_Op;
   function Compose (L, R : Cyclic_Op) return Cyclic_Op;
   function Compose (L, R : Pauli_Op) return Pauli_Op;
   function To_Pauli (O : Field_Op) return Pauli_Op;
   function To_Field (O : Pauli_Op) return Field_Op
     with Post => To_Pauli (To_Field'Result) = O;
   function Apply (O : Field_Op; J : Bits) return Action;
   function Apply (O : Cyclic_Op; J : Bits) return Action;
   function Apply (O : Pauli_Op; J : Bits) return Action;

   function Get (W : Word; I : Lane) return GF4;
   function Put (W : Word; I : Lane; V : GF4) return Word;
   function Packed_Add (A, B : Word) return Word
     with Post => Packed_Add'Result = (A xor B);
   function Packed_Mul (A, B : Word) return Word;
end Qec_Four_State;
