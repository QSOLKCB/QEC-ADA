-- SPDX-License-Identifier: MPL-2.0
package body QEC_History_Cost with SPARK_Mode => On is
   function Pair_Cost (A, B : Pauli_State) return Cost is
     (if A = 0 and B = 0 then 0
      elsif A = B then 7
      elsif A = 0 or B = 0 then 6 else 12);

   function Single_Cost (A : Pauli_State) return Cost is
     (if A = 0 then 0 else 6);

   function Readout_Cost (A : Readout_State) return Cost is
     (if A = 0 then 0 else 3);
end QEC_History_Cost;
