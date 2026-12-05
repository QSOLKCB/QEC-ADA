-- SPDX-License-Identifier: MPL-2.0
with QEC_GF3;
with QEC_Gate_Step; use QEC_Gate_Step;
with QEC_Proof_Kernel;
package body QEC_Finite_Circuit is
   function Make_SUM
     (Control, Target : Species_Index; DX, DY : Shift;
      W : QEC_Gate_Step.Weight) return Gate is
   begin
      if Control = Target then
         raise Constraint_Error with "SUM requires distinct species";
      end if;
      return (Kind => SUM_Gate, A => Control, B => Target,
              DX => DX, DY => DY, W => W);
   end Make_SUM;

   function Make_SWAP (Left, Right : Species_Index) return Gate is
   begin
      if Left = Right then
         raise Constraint_Error with "SWAP requires distinct species";
      end if;
      return (Kind => SWAP_Gate, A => Left, B => Right,
              DX => 0, DY => 0, W => 1);
   end Make_SWAP;

   procedure Replay
     (LX, LY : Period; Species : Species_Count;
      Gates : Circuit; Backward : Boolean;
      X, Z : in out QEC_Linear_GF3.Vector)
   is
      N : constant Positive := LX * LY * Species;
      function Index_Of (I, J : Integer; S : Species_Index) return Positive is
        (QEC_Proof_Kernel.Site (LX, LY, Species, I, J, S));

      procedure Apply (G : Gate) is
         W : constant Weight := (if Backward then Inverse_Weight (G.W) else G.W);
         A, B : Positive;
         P, Result : Pair_State;
      begin
         for I in 0 .. LX - 1 loop
            for J in 0 .. LY - 1 loop
               A := Index_Of (I + G.DX, J + G.DY, G.A);
               B := Index_Of (I, J, G.B);
               P := (XC => Digit (X (A)), ZC => Digit (Z (A)),
                     XT => Digit (X (B)), ZT => Digit (Z (B)));
               case G.Kind is
                  when SUM_Gate =>
                     Result := Apply_SUM (P, W);
                  when SWAP_Gate =>
                     Result := Apply_SWAP (P);
                  when Uninitialized =>
                     raise Constraint_Error with "uninitialized gate";
               end case;
               X (A) := QEC_GF3.Trit (Result.XC);
               Z (A) := QEC_GF3.Trit (Result.ZC);
               X (B) := QEC_GF3.Trit (Result.XT);
               Z (B) := QEC_GF3.Trit (Result.ZT);
            end loop;
         end loop;
      end Apply;
   begin
      if X'First /= 1 or else Z'First /= 1 or else
        X'Length /= N or else Z'Length /= N or else
        Gates'Length > Max_Gates
      then
         raise Constraint_Error with "circuit bounds";
      end if;
      -- Validate the entire circuit before any mutation. Different species
      -- ensure all translated pairs in one gate layer are disjoint.
      for G of Gates loop
         if G.Kind = Uninitialized then
            raise Constraint_Error with "uninitialized gate";
         end if;
         if G.A = G.B or else G.A >= Species or else G.B >= Species
           or else (G.Kind = SWAP_Gate and then
                    (G.DX /= 0 or else G.DY /= 0 or else G.W /= 1))
         then
            raise Constraint_Error with "invalid gate";
         end if;
      end loop;
      if Backward then
         for I in reverse Gates'Range loop
            Apply (Gates (I));
         end loop;
      else
         for I in Gates'Range loop
            Apply (Gates (I));
         end loop;
      end if;
   end Replay;
end QEC_Finite_Circuit;
