-- SPDX-License-Identifier: MPL-2.0
package body QEC_Dixon_Primitives with SPARK_Mode => On is
   function Encode (A : C_Index; B : H_Index; C : O_Index) return Channel is
     (32 * A + 8 * B + C);
   function Partner (I : Channel) return Channel is
     (if I < 32 then I + 32 else I - 32);
   function Column (I : Channel; R : Check_Index) return Trit is
     (case R is when 0 => 1, when 1 => I mod 3,
      when 2 => (I / 3) mod 3, when 3 => (I / 9) mod 3,
      when 4 => (I / 27) mod 3);
   function Add_Term (Sum, A, B : Trit) return Trit is
     ((Sum + A * B) mod 3);
   function Term (A, B : Coefficient; Negative : Boolean) return Product_Term is
     (if Negative then -(A * B) else A * B);
end QEC_Dixon_Primitives;
