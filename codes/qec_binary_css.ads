-- SPDX-License-Identifier: MPL-2.0
package QEC_Binary_CSS is
   Max_Width : constant := 128;
   subtype Bit is Integer range 0 .. 1;
   type Vector is array (Positive range <>) of Bit;
   type Matrix is array (Positive range <>, Positive range <>) of Bit;
   type Outcome is
     (Stabilizer_Equivalent_Success, Nontrivial_Logical, Detected_Unresolved);
   function Classify (HX, HZ : Matrix; X, Z : Vector) return Outcome;
end QEC_Binary_CSS;
