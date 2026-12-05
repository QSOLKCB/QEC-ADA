-- SPDX-License-Identifier: MPL-2.0
package body QEC_Trust_Gate with SPARK_Mode => On is
   function Decide
     (Used : Used_Count;
      Operator_Authorized, Verified, Client_Matches, Spent, Operation_Revoked,
      Signer_Revoked, Capability_Revoked, Policy_Revoked : Boolean)
      return Decision is
      R : Reason;
   begin
      if Used = Capacity then
         return (Ledger_Full, False, Used);
      elsif not Operator_Authorized then
         R := Unauthorized_Operator;
      elsif not Client_Matches then
         R := Wrong_Client;
      elsif not Verified then
         R := Composition_Denied;
      elsif Spent then
         R := Replayed_Operation;
      elsif Operation_Revoked then
         R := Revoked_Operation;
      elsif Signer_Revoked then
         R := Revoked_Signer;
      elsif Capability_Revoked then
         R := Revoked_Capability;
      elsif Policy_Revoked then
         R := Revoked_Policy;
      else
         R := Allow;
      end if;
      if R = Allow then
         return (R, True, Used + 1);
      end if;
      return (R, False, Used);
   end Decide;
   function Decide_Revocation
     (Used : Used_Count; Operator_Authorized, Already : Boolean)
      return Decision is
   begin
      if not Operator_Authorized then
         return (Unauthorized_Operator, False, Used);
      elsif Already then
         return (Already_Revoked, False, Used);
      elsif Used = Capacity then
         return (Ledger_Full, False, Used);
      end if;
      return (Revocation_Accepted, True, Used + 1);
   end Decide_Revocation;
end QEC_Trust_Gate;
