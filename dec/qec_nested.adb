--  SPDX-License-Identifier: MPL-2.0
with Qec_Four_State; use Qec_Four_State;
package body Qec_Nested is
   use type Outer.Pattern;
   use type Outer.Syndrome;

   function Local (Nibble : Label) return Pauli_Op is
      X : constant Label := 2 * (Nibble and 1) + (Nibble / 4 and 1);
      Z : constant Label := 2 * (Nibble / 2 and 1) + (Nibble / 8 and 1);
      Op : constant Pauli_Op := (P0, Bits'Val (X), Bits'Val (Z));
   begin
      --  The field phase uses the trace-dual Z basis.
      return To_Pauli (To_Field (Op));
   end Local;

   function Pack (V : Blocks) return Words is
      W : Words := [others => 0];
   begin
      for I in Outer.Site loop
         W (A) := W (A) or Outer.Local_Error (I, Local (V (I) mod 16));
         W (B) := W (B) or Outer.Local_Error (I, Local (V (I) / 16));
      end loop;
      return W;
   end Pack;

   function Unpack (V : Words) return Blocks is
      Result : Blocks := [others => 0];
   begin
      for I in Outer.Site loop
         for K in Pair loop
            for Bit in 0 .. 3 loop
               if (V (K) / 2 ** (Natural (I) + 5 * Bit)) mod 2 = 1 then
                  Result (I) := Result (I) or 2 ** (4 * Pair'Pos (K) + Bit);
               end if;
            end loop;
         end loop;
      end loop;
      return Result;
   end Unpack;

   function Measure (V : Blocks) return Measurements is
      W : constant Words := Pack (V);
   begin
      if Unpack (W) /= V then
         raise Program_Error;
      end if;
      return [Outer.Measure (W (A)), Outer.Measure (W (B))];
   end Measure;

   function Recover (S : Measurements) return Decision is
      W : Words;
   begin
      for K in Pair loop
         declare
            D : constant Outer.Decision := Outer.Decode (S (K));
         begin
            if not D.Found then
               return (Found => False);
            end if;
            if Outer.Measure (D.Correction) /= S (K) then
               raise Program_Error;
            end if;
            W (K) := D.Correction;
         end;
      end loop;
      return (True, Unpack (W));
   end Recover;
end Qec_Nested;
