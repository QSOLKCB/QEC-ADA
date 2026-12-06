-- SPDX-License-Identifier: MPL-2.0
package body QEC_Recovery_Gate with SPARK_Mode => On is
   function Step (Current : State; Checkpoint_OK, Matches : Boolean)
      return State is
   begin
      case Current is
         when Valid =>
            if Matches then
               return Verified;
            end if;
            return Suspect;
         when Suspect =>
            if Checkpoint_OK then
               return Recovering;
            end if;
            return Refused;
         when Recovering =>
            if Checkpoint_OK and Matches then
               return Verified;
            end if;
            return Refused;
         when Verified | Refused =>
            return Current;
      end case;
   end Step;

   function Publish (Current : State; Full_Match : Boolean) return Boolean is
     (Current = Verified and then Full_Match);
end QEC_Recovery_Gate;
