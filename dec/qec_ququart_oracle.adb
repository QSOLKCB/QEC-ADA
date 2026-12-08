-- SPDX-License-Identifier: MPL-2.0
with Qec_Four_State; use Qec_Four_State;
package body Qec_Ququart_Oracle is
   subtype Lane_Error is Pattern range 0 .. 1023;
   type Checks is array (Natural range 0 .. 3) of Lane_Error;
   G : constant Checks := (201, 402, 773, 554);
   function Parity (V : Pattern) return Natural is
      X : Pattern := V;
      P : Natural := 0;
   begin
      while X /= 0 loop
         P := 1 - P;
         X := X and (X - 1);
      end loop;
      return P;
   end Parity;
   function Pairing (A, B : Lane_Error) return Natural is
     (Parity (((A and 31) and (B / 32)) xor ((B and 31) and (A / 32))));
   function Lane_Syndrome (E : Lane_Error) return Syndrome is
      S : Syndrome := 0;
   begin
      for I in G'Range loop
         S := S or Syndrome (Pairing (E, G (I)) * 2 ** I);
      end loop;
      return S;
   end Lane_Syndrome;
   type Lane_Info is array (Lane_Error) of Syndrome;
   function Build_Syndromes return Lane_Info is
      R : Lane_Info;
   begin
      for E in Lane_Error loop
         R (E) := Lane_Syndrome (E);
      end loop;
      return R;
   end Build_Syndromes;
   Syndromes : constant Lane_Info := Build_Syndromes;
   type Span_Map is array (Lane_Error) of Boolean;
   function Build_Span return Span_Map is
      R : Span_Map := (others => False);
      E : Lane_Error;
   begin
      for A of G loop
         for B of G loop
            if Pairing (A, B) /= 0 then
               raise Program_Error with "noncommuting checks";
            end if;
         end loop;
      end loop;
      for M in 0 .. 15 loop
         E := 0;
         for I in G'Range loop
            if (M / 2 ** I) mod 2 = 1 then
               E := E xor G (I);
            end if;
         end loop;
         if R (E) then
            raise Program_Error with "dependent checks";
         end if;
         R (E) := True;
      end loop;
      return R;
   end Build_Span;
   Stabilizers : constant Span_Map := Build_Span;

   function Local_Error (S : Site; O : Pauli_Op) return Pattern is
      X : constant Natural := Bits'Pos (O.X);
      Z : constant Natural := Bits'Pos (O.Z);
      K : constant Natural := Natural (S);
   begin
      return Pattern ((X / 2) * 2 ** K + (Z / 2) * 2 ** (K + 5) +
               (X mod 2) * 2 ** (K + 10) + (Z mod 2) * 2 ** (K + 15));
   end Local_Error;
   function Measure (E : Pattern) return Syndrome is
     (Syndromes (E and 1023) or (16 * Syndromes (E / 1024)));
   type Lookup is array (Syndrome) of Decision;
   function Build_Table return Lookup is
      R : Lookup := (others => (Found => False));
      E : Pattern;
      S : Syndrome;
   begin
      R (0) := (True, 0);
      for K in Site loop
         for X in Bits loop
            for Z in Bits loop
               if X /= B00 or Z /= B00 then
                  E := Local_Error (K, (P0, X, Z));
                  S := Measure (E);
                  if R (S).Found then
                     raise Program_Error with "radius-one collision";
                  end if;
                  R (S) := (True, E);
               end if;
            end loop;
         end loop;
      end loop;
      return R;
   end Build_Table;
   Table : constant Lookup := Build_Table;
   function Decode (S : Syndrome) return Decision is (Table (S));
   function Weight (E : Pattern) return Natural is
      A : constant Pattern := E and 1023;
      B : constant Pattern := E / 1024;
      M : Pattern := (A or (A / 32) or B or (B / 32)) and 31;
      N : Natural := 0;
   begin
      while M /= 0 loop
         N := N + 1;
         M := M and (M - 1);
      end loop;
      return N;
   end Weight;
   function Is_Stabilizer (E : Pattern) return Boolean is
     (Stabilizers (E and 1023) and Stabilizers (E / 1024));
end Qec_Ququart_Oracle;
