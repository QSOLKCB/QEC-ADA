-- SPDX-License-Identifier: MPL-2.0
-- Independently implemented from NEXUS v1.0.0 docs/LATTICE.md (MPL-2.0).
with Interfaces; use Interfaces;
with Qec_Four_State; use Qec_Four_State;
package body Qec_Nexus_503 is
   function Mix (N : U32) return U32 is
      X : U32 := N;
   begin
      X := (X xor Shift_Right (X, 16)) * 16#21F0_AAAD#;
      X := (X xor Shift_Right (X, 15)) * 16#735A_2D97#;
      return X xor Shift_Right (X, 15);
   end Mix;
   procedure Validate (Cells : Natural) is
   begin
      if Cells < 2 or else Cells > Max_Cells or else Cells mod 2 /= 0 then
         raise Constraint_Error with "invalid cell count";
      end if;
   end Validate;
   function Seeded (Cells : Natural; Seed : U32) return State is
   begin
      Validate (Cells);
      declare
         S : State (0 .. Cells * 12 - 1);
      begin
         for I in S'Range loop
            S (I) := Z4'Val (Natural (Mix (Mix (Seed xor 16#6E65_7875#) +
               U32 (I / 12) * 16#9E37_79B1# + U32 (I mod 12) * 16#7F4A_7C15#) and 3));
         end loop;
         return S;
      end;
   end Seeded;
   procedure Step (S : in out State; Seed : U32; Round : Natural;
                   Inverse : Boolean := False) is
      Cells : constant Natural := S'Length / 12;
      H : constant U32 := Mix (Rotate_Left (Seed, 7) xor
                        (U32 (Round) * 16#2545_F491#) xor 16#734C_4154#);
      Matching : constant Natural := Natural (H and 3);
      Flip : constant Boolean := (H and 4) /= 0;
      F : constant Face := Natural (Shift_Right (H, 3) and 7);
      procedure Couple is
         A, B : Natural;
         Temp : Z4;
      begin
         for P in 0 .. Cells / 2 - 1 loop
            A := ((2 * P + Round mod 2) mod Cells) * 12;
            B := ((A / 12 + 1) mod Cells) * 12;
            for K of T (F) loop
               Temp := S (A + K);
               S (A + K) := S (B + K);
               S (B + K) := Temp;
            end loop;
         end loop;
      end Couple;
      procedure Local is
         A, B, Increment, W : Natural;
      begin
         for C in 0 .. Cells - 1 loop
            for J in Edge loop
               if Colour (J) = Matching then
                  A := 12 * C + E (J) ((if Flip then 2 else 1));
                  B := 12 * C + E (J) ((if Flip then 1 else 2));
                  W := Natural (Mix (Seed + U32 (Round) * 16#27D4_EB2F# +
                     U32 (C) * 16#1656_67B1# + U32 (Owner (J)) * 16#9E37_79B1#) mod 3);
                  Increment := 1 + (Z4'Pos (S (A)) + W + J + C) mod 3;
                  S (B) := Add (S (B), Z4'Val (if Inverse then 4 - Increment else Increment));
               end if;
            end loop;
         end loop;
      end Local;
   begin
      Validate (Cells);
      if S'First /= 0 or else S'Length mod 12 /= 0 or else Round >= Max_Rounds then
         raise Constraint_Error with "invalid state or round";
      end if;
      if Inverse then
         Couple;
         Local;
      else
         Local;
         Couple;
      end if;
   end Step;
   function Walk (D, Lane, Rounds : Natural; Inverse : Boolean) return Natural is
      F, Q : Natural;
   begin
      if D > 11 or else Lane > 2 or else Rounds > Max_Rounds then
         raise Constraint_Error;
      end if;
      F := ((Lane + 1) mod 3) * (Rounds mod 12);
      Q := Rounds mod 4;
      return 4 * ((D / 4 + (if Inverse then 36 - F else F)) mod 3) +
                 ((D mod 4 + (if Inverse then 4 - Q else Q)) mod 4);
   end Walk;
end Qec_Nexus_503;
