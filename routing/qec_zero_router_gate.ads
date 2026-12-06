-- SPDX-License-Identifier: MPL-2.0
package QEC_Zero_Router_Gate with SPARK_Mode => On is
   function Eligible (Resource_Free, Slot_Free, Path_Valid : Boolean)
      return Boolean
     with Global => null,
          Post => Eligible'Result =
            (Resource_Free and then Slot_Free and then Path_Valid);
end QEC_Zero_Router_Gate;
