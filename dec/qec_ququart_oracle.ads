-- SPDX-License-Identifier: MPL-2.0
with Qec_Four_State;
package Qec_Ququart_Oracle is
   -- Low ten bits: high qubit lane of each ququart; next ten: low lane.
   -- Within each lane, X occupies bits 0..4 and Z bits 5..9.
   type Pattern is mod 2 ** 20;
   type Syndrome is mod 2 ** 8;
   type Site is range 0 .. 4;
   type Decision (Found : Boolean := False) is record
      case Found is
         when True => Correction : Pattern;
         when False => null;
      end case;
   end record;
   function Local_Error (S : Site; O : Qec_Four_State.Pauli_Op) return Pattern;
   function Measure (E : Pattern) return Syndrome;
   function Decode (S : Syndrome) return Decision;
   -- Evaluation only: never pass a planted error to Decode.
   function Weight (E : Pattern) return Natural;
   function Is_Stabilizer (E : Pattern) return Boolean;
end Qec_Ququart_Oracle;
