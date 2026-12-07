-- SPDX-License-Identifier: MPL-2.0
package QEC_Adaptive_Gate with SPARK_Mode => On is
   type Trit is mod 3;
   subtype Index is Positive range 1 .. 64;
   type Vector is array (Index) of Trit;

   function Repair (Observed, Delta : Vector) return Vector
     with Global => null,
       Post => (for all I in Index =>
         Repair'Result (I) = Observed (I) - Delta (I));

   function May_Publish (Expected, Candidate : Vector; Legacy_OK : Boolean)
     return Boolean
     with Global => null,
       Post => May_Publish'Result = (Legacy_OK and then Expected = Candidate);
end QEC_Adaptive_Gate;
