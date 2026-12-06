-- SPDX-License-Identifier: MPL-2.0
package body QEC_Tomo_Primitives with SPARK_Mode => On is
   function Accumulate (S, A, D : Trit) return Trit is ((S + A * D) mod 3);
   function Append (S : Prefix; D : Trit) return Packed is (3 * S + D);
end QEC_Tomo_Primitives;
