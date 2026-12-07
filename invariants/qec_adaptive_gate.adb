-- SPDX-License-Identifier: MPL-2.0
package body QEC_Adaptive_Gate with SPARK_Mode => On is
   function Repair (Observed, Correction : Vector) return Vector is
      Result : Vector := [others => 0];
   begin
      for I in Index loop
         Result (I) := (Observed (I) - Correction (I)) mod 3;
         pragma Loop_Invariant
           (for all J in Index'First .. I =>
              Result (J) = (Observed (J) - Correction (J)) mod 3);
      end loop;
      return Result;
   end Repair;

   function May_Publish (Expected, Candidate : Vector; Legacy_OK : Boolean)
     return Boolean is (Legacy_OK and then Expected = Candidate);
end QEC_Adaptive_Gate;
