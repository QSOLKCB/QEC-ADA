-- SPDX-License-Identifier: MPL-2.0
package body QEC_Proof_Kernel with SPARK_Mode => On is
   function Add (A, B : Digit) return Digit is ((A + B) mod 3);
   function Negate (A : Digit) return Digit is ((-A) mod 3);
   function Scale (Value : Digit; Pivot : Nonzero) return Digit is
     ((Value * Pivot) mod 3);
   function Eliminate (Value, Factor, Pivot_Value : Digit) return Digit is
     ((Value - Factor * Pivot_Value) mod 3);
   function Cell (LX, LY : Period; I, J : Coordinate) return Cell_Index is
     ((I mod LX) * LY + (J mod LY) + 1);
   function Site
     (LX, LY : Period; Species : Species_Count;
      I, J : Coordinate; S : Species_Index) return Lattice_Index is
     ((Cell (LX, LY, I, J) - 1) * Species + S + 1);
   function Slot (J : Toric_Site; X, Z : Digit) return Candidate_Index is
     (1 + 8 * (J - 1) + 3 * X + Z);
   function Contribution (HX, HZ, X, Z : Digit) return Pair is
     ((SX => (HX * Z) mod 3, SZ => (-HZ * X) mod 3));
   function Bound_To_Check
     (HX, HZ, X, Z : Digit; Stored : Pair) return Boolean is
     (Stored.SX = (HX * Z) mod 3 and then Stored.SZ = (-HZ * X) mod 3);
   function May_Return (Canonical, Matches, Conflict : Boolean) return Boolean is
     (Canonical and then Matches and then not Conflict);
end QEC_Proof_Kernel;
