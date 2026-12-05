-- SPDX-License-Identifier: MPL-2.0
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Text_IO; use Ada.Text_IO;
with QEC_Trust_Gate; use QEC_Trust_Gate;
procedure QEC_Trust_CLI is
   function Read_Count (S : String) return Used_Count is
   begin
      if S'Length not in 1 .. 3 then
         raise Constraint_Error;
      end if;
      for C of S loop
         if C not in '0' .. '9' then
            raise Constraint_Error;
         end if;
      end loop;
      return Used_Count'Value (S);
   end Read_Count;

   procedure Run is
      Used : constant Used_Count := Read_Count (Argument (1));
      Flags : constant String := Argument (2);
      D : Decision;
   begin
      if Flags'Length /= 8 and then Flags'Length /= 2 then
         raise Constraint_Error;
      end if;
      for C of Flags loop
         if C not in '0' .. '1' then
            raise Constraint_Error;
         end if;
      end loop;
      if Flags'Length = 8 then
         D := Decide (Used, Flags (1) = '1', Flags (2) = '1',
                      Flags (3) = '1', Flags (4) = '1', Flags (5) = '1',
                      Flags (6) = '1', Flags (7) = '1', Flags (8) = '1');
      else
         D := Decide_Revocation (Used, Flags (1) = '1', Flags (2) = '1');
      end if;
      Put_Line (Reason'Image (D.Verdict) & " " &
                Boolean'Image (D.Append_Event) &
                Used_Count'Image (D.Next_Count));
   end Run;
begin
   if Argument_Count /= 2 then
      raise Constraint_Error;
   end if;
   Run;
exception
   when Constraint_Error =>
      Put_Line (Standard_Error, "invalid trust gate input");
      Set_Exit_Status (Failure);
end QEC_Trust_CLI;
