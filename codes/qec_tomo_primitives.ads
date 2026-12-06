-- SPDX-License-Identifier: MPL-2.0
package QEC_Tomo_Primitives with SPARK_Mode => On is
   subtype Trit is Natural range 0 .. 2;
   subtype Prefix is Natural range 0 .. 6_560;
   subtype Packed is Natural range 0 .. 19_682;
   function Accumulate (S, A, D : Trit) return Trit
     with Global => null, Post => Accumulate'Result = (S + A * D) mod 3;
   function Append (S : Prefix; D : Trit) return Packed
     with Global => null, Post => Append'Result = 3 * S + D
       and then Append'Result / 3 = S and then Append'Result mod 3 = D;
end QEC_Tomo_Primitives;
