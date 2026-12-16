--  SPDX-License-Identifier: MPL-2.0
with Qec_Ququart_Oracle;
package Qec_Nested is
   package Outer renames Qec_Ququart_Oracle;
   type Label is mod 256;
   type Blocks is array (Outer.Site) of Label;
   type Pair is (A, B);
   type Words is array (Pair) of Outer.Pattern;
   type Measurements is array (Pair) of Outer.Syndrome;
   type Decision (Found : Boolean := False) is record
      case Found is
         when True => Frame : Blocks;
         when False => null;
      end case;
   end record;

   --  Phase-free transport. The physical error is simulator-only.
   function Pack (V : Blocks) return Words;
   function Unpack (V : Words) return Blocks;
   function Measure (V : Blocks) return Measurements;

   --  Only the two measured syndrome bytes enter recovery.
   function Recover (S : Measurements) return Decision;
end Qec_Nested;
