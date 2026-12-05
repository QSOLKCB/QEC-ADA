-- SPDX-License-Identifier: MPL-2.0
-- Actual executing local gate kernel; separate scoped SPARK target.
package QEC_Gate_Step with SPARK_Mode => On is
   subtype Digit is Integer range 0 .. 2;
   subtype Weight is Digit range 1 .. 2;
   type Pair_State is record
      XC, ZC, XT, ZT : Digit;
   end record;

   function Apply_SUM (P : Pair_State; W : Weight) return Pair_State
     with Global => null,
          Post => Apply_SUM'Result.XC = P.XC
            and then Apply_SUM'Result.ZT = P.ZT
            and then Apply_SUM'Result.XT = (P.XT + W * P.XC) mod 3
            and then Apply_SUM'Result.ZC = (P.ZC - W * P.ZT) mod 3;

   function Apply_SWAP (P : Pair_State) return Pair_State
     with Global => null,
          Post => Apply_SWAP'Result =
            (XC => P.XT, ZC => P.ZT, XT => P.XC, ZT => P.ZC);

   function Inverse_Weight (W : Weight) return Weight
     with Global => null,
          Post => (W + Inverse_Weight'Result) mod 3 = 0;
end QEC_Gate_Step;
