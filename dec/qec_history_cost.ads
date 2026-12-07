-- SPDX-License-Identifier: MPL-2.0
package QEC_History_Cost with SPARK_Mode => On is
   subtype Pauli_State is Natural range 0 .. 8;
   subtype Readout_State is Natural range 0 .. 2;
   subtype Cost is Natural range 0 .. 12;

   function Pair_Cost (A, B : Pauli_State) return Cost
     with Global => null,
       Post => ((Pair_Cost'Result = 0) = (A = 0 and B = 0))
         and then (if A /= 0 or B /= 0 then Pair_Cost'Result >= 6 else True)
         and then Pair_Cost'Result =
           (if A = 0 and B = 0 then 0
            elsif A = B then 7
            elsif A = 0 or B = 0 then 6 else 12);

   function Single_Cost (A : Pauli_State) return Cost
     with Global => null,
       Post => Single_Cost'Result = (if A = 0 then 0 else 6);

   function Readout_Cost (A : Readout_State) return Cost
     with Global => null,
       Post => Readout_Cost'Result = (if A = 0 then 0 else 3);
end QEC_History_Cost;
