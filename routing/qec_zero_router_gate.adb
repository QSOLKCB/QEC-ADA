-- SPDX-License-Identifier: MPL-2.0
package body QEC_Zero_Router_Gate with SPARK_Mode => On is
   function Eligible (Resource_Free, Slot_Free, Path_Valid : Boolean)
      return Boolean is
     (Resource_Free and then Slot_Free and then Path_Valid);
end QEC_Zero_Router_Gate;
