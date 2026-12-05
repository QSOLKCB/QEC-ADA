-- SPDX-License-Identifier: MPL-2.0
-- Executing local admission decision; cryptography and durable storage
-- are separate trusted boundaries, not assumed proved by this package.
package QEC_Trust_Gate with SPARK_Mode => On is
   Capacity : constant := 256;
   subtype Used_Count is Natural range 0 .. Capacity;
   type Reason is
     (Allow, Ledger_Full, Wrong_Client, Composition_Denied,
      Replayed_Operation, Revoked_Operation, Revoked_Signer,
      Revoked_Capability, Revoked_Policy, Unauthorized_Operator,
      Already_Revoked, Revocation_Accepted);
   type Decision is record
      Verdict : Reason;
      Append_Event : Boolean;
      Next_Count : Used_Count;
   end record;

   function Decide
     (Used : Used_Count;
      Operator_Authorized, Verified, Client_Matches, Spent, Operation_Revoked,
      Signer_Revoked, Capability_Revoked, Policy_Revoked : Boolean)
      return Decision
     with Global => null,
          Post =>
            Decide'Result.Append_Event = (Decide'Result.Verdict = Allow)
            and then Decide'Result.Next_Count =
              (if Decide'Result.Verdict = Allow and then Used < Capacity
               then Used + 1 else Used)
            and then Decide'Result.Verdict =
              (if Used = Capacity then Ledger_Full
               elsif not Operator_Authorized then Unauthorized_Operator
               elsif not Client_Matches then Wrong_Client
               elsif not Verified then Composition_Denied
               elsif Spent then Replayed_Operation
               elsif Operation_Revoked then Revoked_Operation
               elsif Signer_Revoked then Revoked_Signer
               elsif Capability_Revoked then Revoked_Capability
               elsif Policy_Revoked then Revoked_Policy
               else Allow)
            and then
              (if Decide'Result.Verdict = Allow then
                 Operator_Authorized and Verified and Client_Matches and not Spent
                 and not Operation_Revoked and not Signer_Revoked
                 and not Capability_Revoked and not Policy_Revoked
                 and Used < Capacity);
   function Decide_Revocation
     (Used : Used_Count; Operator_Authorized, Already : Boolean)
      return Decision
     with Global => null,
          Post =>
            Decide_Revocation'Result.Verdict =
              (if not Operator_Authorized then Unauthorized_Operator
               elsif Already then Already_Revoked
               elsif Used = Capacity then Ledger_Full
               else Revocation_Accepted)
            and then Decide_Revocation'Result.Append_Event =
              (Operator_Authorized and not Already and Used < Capacity)
            and then Decide_Revocation'Result.Next_Count =
              (if Operator_Authorized and not Already and Used < Capacity
               then Used + 1 else Used);
end QEC_Trust_Gate;
