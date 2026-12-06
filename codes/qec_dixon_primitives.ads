-- SPDX-License-Identifier: MPL-2.0
package QEC_Dixon_Primitives with SPARK_Mode => On is
   subtype Channel is Natural range 0 .. 63;
   subtype C_Index is Natural range 0 .. 1;
   subtype H_Index is Natural range 0 .. 3;
   subtype O_Index is Natural range 0 .. 7;
   subtype Trit is Natural range 0 .. 2;
   subtype Check_Index is Natural range 0 .. 4;
   subtype Coefficient is Long_Long_Integer range -1_000_000 .. 1_000_000;
   subtype Product_Term is Long_Long_Integer range
     -1_000_000_000_000 .. 1_000_000_000_000;
   function Encode (A : C_Index; B : H_Index; C : O_Index) return Channel
     with Global => null,
          Post => Encode'Result = 32 * A + 8 * B + C
            and then Encode'Result / 32 = A
            and then (Encode'Result / 8) mod 4 = B
            and then Encode'Result mod 8 = C;
   function Partner (I : Channel) return Channel
     with Global => null,
          Post => Partner'Result = (if I < 32 then I + 32 else I - 32)
            and then Partner'Result /= I;
   function Column (I : Channel; R : Check_Index) return Trit
     with Global => null,
          Post => Column'Result =
            (case R is when 0 => 1, when 1 => I mod 3,
             when 2 => (I / 3) mod 3, when 3 => (I / 9) mod 3,
             when 4 => (I / 27) mod 3);
   function Add_Term (Sum, A, B : Trit) return Trit
     with Global => null, Post => Add_Term'Result = (Sum + A * B) mod 3;
   function Term (A, B : Coefficient; Negative : Boolean) return Product_Term
     with Global => null,
          Post => Term'Result = (if Negative then -(A * B) else A * B);
end QEC_Dixon_Primitives;
