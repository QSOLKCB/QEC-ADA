-- SPDX-License-Identifier: MPL-2.0
-- Diagnostic candidate arithmetic only; no trust ledger or decoder access.
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Text_IO; use Ada.Text_IO;
with QEC_Adaptive_Gate;
procedure QEC_Adaptive_CLI is
   package G renames QEC_Adaptive_Gate;
   Line : String (1 .. 194);
   Last : Natural;
   Count : Natural := 0;

   function Read_Vector (S : String) return G.Vector is
      V : G.Vector;
   begin
      if S'Length /= 64 then
         raise Constraint_Error;
      end if;
      for I in G.Index loop
         if S (S'First + I - 1) not in '0' .. '2' then
            raise Constraint_Error;
         end if;
         V (I) := G.Trit
           (Character'Pos (S (S'First + I - 1)) - Character'Pos ('0'));
      end loop;
      return V;
   end Read_Vector;

   function Image (V : G.Vector) return String is
      S : String (1 .. 64);
   begin
      for I in G.Index loop
         S (I) := Character'Val (Character'Pos ('0') + Integer (V (I)));
      end loop;
      return S;
   end Image;
begin
   if Argument_Count /= 0 then
      raise Constraint_Error;
   end if;
   while not End_Of_File loop
      if Count = 8192 then
         raise Constraint_Error;
      end if;
      Get_Line (Line, Last);
      if Last /= 193 or else Line (1) not in '0' .. '1' then
         raise Constraint_Error;
      end if;
      Count := Count + 1;
      declare
         Expected : constant G.Vector := Read_Vector (Line (2 .. 65));
         Observed : constant G.Vector := Read_Vector (Line (66 .. 129));
         Correction : constant G.Vector := Read_Vector (Line (130 .. 193));
         Candidate : constant G.Vector := G.Repair (Observed, Correction);
         Allowed : constant Boolean :=
           G.May_Publish (Expected, Candidate, Line (1) = '1');
      begin
         Put_Line ((if Allowed then "1" else "0") & Image (Candidate));
      end;
   end loop;
exception
   when Constraint_Error | End_Error =>
      Put_Line (Standard_Error, "invalid adaptive laboratory input");
      Set_Exit_Status (Failure);
end QEC_Adaptive_CLI;
