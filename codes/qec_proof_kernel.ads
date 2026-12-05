-- SPDX-License-Identifier: MPL-2.0
-- Executing bounded GF(3) primitives; not a shadow decoder.
package QEC_Proof_Kernel with SPARK_Mode => On is
   subtype Digit is Integer range 0 .. 2;
   subtype Nonzero is Digit range 1 .. 2;
   subtype Period is Positive range 1 .. 6;
   subtype Species_Count is Positive range 1 .. 6;
   subtype Species_Index is Natural range 0 .. 5;
   subtype Coordinate is Integer range -6 .. 11;
   subtype Cell_Index is Positive range 1 .. 36;
   subtype Lattice_Index is Positive range 1 .. 216;
   subtype Toric_Site is Positive range 1 .. 72;
   subtype Candidate_Index is Positive range 2 .. 577;

   function Add (A, B : Digit) return Digit
     with Global => null, Post => Add'Result = (A + B) mod 3;
   function Negate (A : Digit) return Digit
     with Global => null, Post => Negate'Result = (-A) mod 3;

   function Scale (Value : Digit; Pivot : Nonzero) return Digit
     with Global => null,
          Post => Scale'Result = (Value * Pivot) mod 3
            and then (if Value = Pivot then Scale'Result = 1)
            and then (Scale'Result * Pivot) mod 3 = Value;
   function Eliminate (Value, Factor, Pivot_Value : Digit) return Digit
     with Global => null,
          Post => Eliminate'Result = (Value - Factor * Pivot_Value) mod 3
            and then
              (if Pivot_Value = 1 and then Value = Factor
               then Eliminate'Result = 0)
            and then (Eliminate'Result + Factor * Pivot_Value) mod 3 = Value;

   function Cell (LX, LY : Period; I, J : Coordinate) return Cell_Index
     with Global => null,
          Post => Cell'Result = (I mod LX) * LY + (J mod LY) + 1
            and then Cell'Result <= LX * LY;
   function Site
     (LX, LY : Period; Species : Species_Count;
      I, J : Coordinate; S : Species_Index) return Lattice_Index
     with Global => null, Pre => S < Species,
          Post => Site'Result =
            ((I mod LX) * LY + (J mod LY)) * Species + S + 1
            and then Site'Result <= LX * LY * Species;

   -- Identity is slot 1; nonidentity operators occupy blocks of eight.
   function Slot (J : Toric_Site; X, Z : Digit) return Candidate_Index
     with Global => null, Pre => X /= 0 or else Z /= 0,
          Post => Slot'Result = 1 + 8 * (J - 1) + 3 * X + Z
            and then Slot'Result in 2 + 8 * (J - 1) .. 1 + 8 * J;

   type Pair is record
      SX, SZ : Digit;
   end record;
   function Contribution (HX, HZ, X, Z : Digit) return Pair
     with Global => null,
          Post => Contribution'Result.SX = (HX * Z) mod 3
            and then Contribution'Result.SZ = (-HZ * X) mod 3;

   function Bound_To_Check
     (HX, HZ, X, Z : Digit; Stored : Pair) return Boolean
     with Global => null,
          Post => Bound_To_Check'Result =
            (Stored.SX = (HX * Z) mod 3
             and then Stored.SZ = (-HZ * X) mod 3);

   function May_Return (Canonical, Matches, Conflict : Boolean) return Boolean
     with Global => null,
          Post => May_Return'Result =
            (Canonical and then Matches and then not Conflict);
end QEC_Proof_Kernel;
