-- SPDX-License-Identifier: MPL-2.0
with QEC_Dixon;
package QEC_Dixon_OPT is
   package D renames QEC_Dixon;
   type Plan (<>) is private;
   function Prepare return Plan;
   function Multiply (P : Plan; X, Y : D.Element) return D.Element;
private
   type Table is array (D.Channel, D.Channel) of D.Signed_Basis;
   type Plan (Ready : Boolean) is record
      Products : Table;
   end record;
end QEC_Dixon_OPT;
