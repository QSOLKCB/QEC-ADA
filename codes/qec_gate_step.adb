-- SPDX-License-Identifier: MPL-2.0
package body QEC_Gate_Step with SPARK_Mode => On is
   function Apply_SUM (P : Pair_State; W : Weight) return Pair_State is
     ((XC => P.XC, ZC => (P.ZC - W * P.ZT) mod 3,
       XT => (P.XT + W * P.XC) mod 3, ZT => P.ZT));

   function Apply_SWAP (P : Pair_State) return Pair_State is
     ((XC => P.XT, ZC => P.ZT, XT => P.XC, ZT => P.ZC));

   function Inverse_Weight (W : Weight) return Weight is (3 - W);
end QEC_Gate_Step;
