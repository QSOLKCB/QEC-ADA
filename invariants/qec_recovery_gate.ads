-- SPDX-License-Identifier: MPL-2.0
-- Executing bounded research transition gate. Booleans are supplied by
-- the independent verifier; this unit does not prove the oracle itself.
package QEC_Recovery_Gate with SPARK_Mode => On is
   type State is (Valid, Suspect, Recovering, Verified, Refused);

   function Step (Current : State; Checkpoint_OK, Matches : Boolean)
      return State
     with Global => null,
          Post => Step'Result =
            (case Current is
               when Valid =>
                 (if Matches then Verified else Suspect),
               when Suspect =>
                 (if Checkpoint_OK then Recovering else Refused),
               when Recovering =>
                 (if Checkpoint_OK and Matches then Verified else Refused),
               when Verified => Verified,
               when Refused => Refused);

   function Publish (Current : State; Full_Match : Boolean) return Boolean
     with Global => null,
          Post => Publish'Result = (Current = Verified and Full_Match);
end QEC_Recovery_Gate;
