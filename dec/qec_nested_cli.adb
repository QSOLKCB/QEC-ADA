--  SPDX-License-Identifier: MPL-2.0
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Text_IO; use Ada.Text_IO;
with Qec_Nested; use Qec_Nested;
procedure Qec_Nested_CLI is
   Hex : constant String := "0123456789abcdef";
   function Nibble (C : Character) return Label is
   begin
      for I in Hex'Range loop
         if Hex (I) = C then
            return Label (I - 1);
         end if;
      end loop;
      raise Constraint_Error;
   end Nibble;
   function Read_Byte (Line : String; Offset : Natural) return Label is
     (16 * Nibble (Line (2 * Offset + 1)) + Nibble (Line (2 * Offset + 2)));
   procedure Emit (X : Label) is
   begin
      Put (Hex (1 + Integer (X / 16)));
      Put (Hex (1 + Integer (X mod 16)));
   end Emit;
   Buffer : String (1 .. 11);
   Last : Natural;
   Observing : Boolean;
begin
   if Argument_Count /= 1 or else Argument (1) not in "measure" | "decode" then
      raise Constraint_Error;
   end if;
   Observing := Argument (1) = "measure";
   loop
      begin
         Get_Line (Buffer, Last);
      exception
         when End_Error => exit;
      end;
      if Observing and then Last = 10 then
         declare
            V : constant Blocks := [for I in Outer.Site => Read_Byte (Buffer, Natural (I))];
         begin
            for S of Measure (V) loop
               Emit (Label (S));
            end loop;
         end;
      elsif not Observing and then Last = 4 then
         declare
            S : constant Measurements :=
              [Outer.Syndrome (Read_Byte (Buffer, 0)), Outer.Syndrome (Read_Byte (Buffer, 1))];
            D : constant Decision := Recover (S);
         begin
            if D.Found then
               for B of D.Frame loop
                  Emit (B);
               end loop;
            else
               Put ('-');
            end if;
         end;
      else
         raise Constraint_Error;
      end if;
      New_Line;
   end loop;
exception
   when Constraint_Error =>
      Put_Line (Standard_Error, "invalid nested request");
      Set_Exit_Status (Failure);
end Qec_Nested_CLI;
