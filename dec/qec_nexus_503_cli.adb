-- SPDX-License-Identifier: MPL-2.0
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Text_IO; use Ada.Text_IO;
with Ada.Strings; use Ada.Strings;
with Ada.Strings.Fixed; use Ada.Strings.Fixed;
with Interfaces; use Interfaces;
with Qec_Nexus_503; use Qec_Nexus_503;
with Qec_Four_State; use Qec_Four_State;
procedure Qec_Nexus_503_Cli is
   function Number (I : Positive) return U32 is
      S : constant String := Argument (I);
   begin
      if S'Length = 0 or else S'Length > 10 or else
         (S'Length > 1 and then S (S'First) = '0')
      then
         raise Constraint_Error;
      end if;
      for C of S loop
         if C not in '0' .. '9' then raise Constraint_Error; end if;
      end loop;
      return U32'Value (S);
   end Number;
   function Img (N : Integer) return String is (Trim (Integer'Image (N), Both));
   procedure Print_State (S : State) is
      Line : String (1 .. S'Length);
   begin
      for I in S'Range loop
         Line (I + 1) := Character'Val (Character'Pos ('0') + Z4'Pos (S (I)));
      end loop;
      Put_Line (Line);
   end Print_State;
begin
   if Argument_Count = 1 and then Argument (1) = "graph" then
      for P of V loop
         Put_Line ("v " & Img (P (1)) & " " & Img (P (2)) & " " & Img (P (3)));
      end loop;
      for J in Edge loop
         Put_Line ("e " & Img (E (J) (1)) & " " & Img (E (J) (2)) &
                   " " & Img (Colour (J)) & " " & Img (Owner (J)));
      end loop;
      for F of T loop
         Put_Line ("t " & Img (F (1)) & " " & Img (F (2)) & " " & Img (F (3)));
      end loop;
   elsif Argument_Count = 1 and then Argument (1) = "atlas" then
      for D in 0 .. 11 loop
         for L in 0 .. 2 loop
            for R in 0 .. 1024 loop
               declare
                  N : constant Natural := Walk (D, L, R, False);
               begin
                  Put_Line (Img (D) & " " & Img (L) & " " & Img (R) &
                            " " & Img (N) & " " & Img (Walk (N, L, R, True)));
               end;
            end loop;
         end loop;
      end loop;
   elsif Argument_Count = 6 and then Argument (1) = "trace" then
      declare
         C : constant Natural := Natural (Number (2));
         R : constant Natural := Natural (Number (3));
         Seed : constant U32 := Number (4);
         Slot : constant Natural := Natural (Number (5));
         Increment : constant Natural := Natural (Number (6));
         S : State := Seeded (C, Seed);
      begin
         if R = 0 or else R > Max_Rounds or else Slot >= S'Length or else Increment > 3 then
            raise Constraint_Error;
         end if;
         S (Slot) := Add (S (Slot), Z4'Val (Increment));
         Print_State (S);
         for I in 0 .. R - 1 loop
            Step (S, Seed, I); Print_State (S);
         end loop;
         for I in reverse 0 .. R - 1 loop
            Step (S, Seed, I, True); Print_State (S);
         end loop;
      end;
   else
      raise Constraint_Error;
   end if;
exception
   when others =>
      Put_Line (Standard_Error, "REFUSED: invalid geometry request");
      Set_Exit_Status (Failure);
end Qec_Nexus_503_Cli;
