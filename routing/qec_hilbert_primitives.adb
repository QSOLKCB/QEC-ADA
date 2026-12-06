-- SPDX-License-Identifier: MPL-2.0
package body QEC_Hilbert_Primitives with SPARK_Mode => On is
   function Carrier (L : Level) return Positive is
     (case L is when 0 => 1, when 1 => 2, when 2 => 4, when 3 => 8,
      when 4 => 16, when 5 => 32, when 6 => 64);
   function Shift (I : Channel) return Active_Tag is (I + 1);
   function Back (T : Active_Tag) return Channel is (T - 1);
   function May_Use (Link, Guard_Open, Endpoints_Open : Boolean;
                     Used : Count; Limit : Capacity) return Boolean is
     (Link and then Guard_Open and then Endpoints_Open and then Used < Limit);
   function Acquire (Used : Count; Limit : Capacity) return Count is
     (if Used < Limit then Used + 1 else raise Constraint_Error);
   function Give_Back (Used : Count) return Count is (Used - 1);
end QEC_Hilbert_Primitives;
