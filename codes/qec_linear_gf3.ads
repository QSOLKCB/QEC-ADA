-- SPDX-License-Identifier: MPL-2.0
with QEC_GF3;
package QEC_Linear_GF3 is
   subtype Trit is QEC_GF3.Trit;
   Max_Width : constant Positive := 96;
   type Vector is array (Positive range <>) of Trit;
   type Matrix is array (Positive range <>, Positive range <>) of Trit;
   function Rank (A : Matrix) return Natural;
   function In_Row_Space (A : Matrix; V : Vector) return Boolean;
end QEC_Linear_GF3;
