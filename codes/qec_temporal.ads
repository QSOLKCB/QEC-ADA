-- SPDX-License-Identifier: MPL-2.0
with QEC_Tomo;
package QEC_Temporal is
   package T renames QEC_Tomo;
   subtype Frame is Natural range 0 .. 17;
   type Observations is array (Frame) of T.Key;
   type Plan (<>) is private;
   function Prepare return Plan;
   function Observe (X : T.Vector) return Observations;
   procedure Reconstruct (P : Plan; O : Observations; X : out T.Vector;
                          Consistent : out Boolean);
private
   subtype Row is Natural range 0 .. 161;
   type Inverse is array (T.Channel, Row) of T.P.Trit;
   type Plan (Ready : Boolean) is record
      Coefficients : Inverse;
   end record;
end QEC_Temporal;
