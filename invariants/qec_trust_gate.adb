-- SPDX-License-Identifier: MPL-2.0
package body QEC_Trust_Gate with SPARK_Mode => On is
   function Decide
     (Used : Used_Count;
      Verified, Client_Matches, Spent, Operation_Revoked,
      Signer_Revoked, Capability_Revoked, Policy_Revoked : Boolean)
      return Decision is
      R : Reason;
   begin
      if Used = Capacity then
         return (Ledger_Full, False, Used);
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
      return (R, True, Used + 1);
   end Decide;
end QEC_Trust_Gate;
