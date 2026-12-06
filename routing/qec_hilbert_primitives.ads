-- SPDX-License-Identifier: MPL-2.0
package QEC_Hilbert_Primitives with SPARK_Mode => On is
   subtype Level is Natural range 0 .. 6;
   subtype Channel is Natural range 0 .. 63;
   subtype Tag is Natural range 0 .. 64;
   subtype Active_Tag is Tag range 1 .. 64;
   subtype Count is Natural range 0 .. 2;
   subtype Capacity is Count range 1 .. 2;
   function Carrier (L : Level) return Positive
     with Global => null, Post => Carrier'Result in 1 .. 64;
   function Shift (I : Channel) return Active_Tag
     with Global => null, Post => Shift'Result = I + 1;
   function Back (T : Active_Tag) return Channel
     with Global => null, Post => Back'Result = T - 1;
   function May_Use (Link, Guard_Open, Endpoints_Open : Boolean;
                     Used : Count; Limit : Capacity) return Boolean
     with Global => null,
          Post => May_Use'Result =
            (Link and then Guard_Open and then Endpoints_Open and then Used < Limit);
   function Acquire (Used : Count; Limit : Capacity) return Count
     with Global => null, Pre => Used < Limit,
          Post => Acquire'Result = Used + 1 and then Acquire'Result <= Limit;
   function Give_Back (Used : Count) return Count
     with Global => null, Pre => Used > 0,
          Post => Give_Back'Result = Used - 1;
end QEC_Hilbert_Primitives;
