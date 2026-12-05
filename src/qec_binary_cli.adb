-- SPDX-License-Identifier: MPL-2.0
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Exceptions; use Ada.Exceptions;
with Ada.Text_IO; use Ada.Text_IO;
with QEC_Binary_CSS; use QEC_Binary_CSS;
procedure QEC_Binary_CLI is
   function Size (I : Positive) return Positive is
      S : constant String := Argument (I);
      N : Integer;
   begin
      if S'Length not in 1 .. 3 then
         raise Constraint_Error with "invalid size";
      end if;
      for C of S loop
         if C not in '0' .. '9' then
            raise Constraint_Error with "invalid size";
         end if;
      end loop;
      N := Integer'Value (S);
      if N not in 1 .. Max_Width then
         raise Constraint_Error with "size outside bounds";
      end if;
      return N;
   end Size;

   function Read_Vector (S : String; N : Positive) return Vector is
      V : Vector (1 .. N);
   begin
      if S'Length /= N then
         raise Constraint_Error with "invalid vector width";
      end if;
      for J in V'Range loop
         case S (S'First + J - 1) is
            when '0' => V (J) := 0;
            when '1' => V (J) := 1;
            when others => raise Constraint_Error with "invalid binary digit";
         end case;
      end loop;
      return V;
   end Read_Vector;

   procedure Run is
      N : constant Positive := Size (1);
      MX : constant Positive := Size (2);
      MZ : constant Positive := Size (3);
      HX : Matrix (1 .. MX, 1 .. N);
      HZ : Matrix (1 .. MZ, 1 .. N);
   begin
      if Argument_Count /= 5 + MX + MZ then
         raise Constraint_Error with "invalid argument count";
      end if;
      for I in HX'Range (1) loop
         declare
            V : constant Vector := Read_Vector (Argument (5 + I), N);
         begin
            for J in V'Range loop
               HX (I, J) := V (J);
            end loop;
         end;
      end loop;
      for I in HZ'Range (1) loop
         declare
            V : constant Vector := Read_Vector (Argument (5 + MX + I), N);
         begin
            for J in V'Range loop
               HZ (I, J) := V (J);
            end loop;
         end;
      end loop;
      Put_Line (Outcome'Image (Classify
        (HX, HZ, Read_Vector (Argument (4), N), Read_Vector (Argument (5), N))));
   end Run;
begin
   if Argument_Count < 5 then
      raise Constraint_Error with "usage: N MX MZ residual-X residual-Z HX-rows HZ-rows";
   end if;
   Run;
exception
   when E : Constraint_Error =>
      Put_Line (Standard_Error, "invalid CSS input: " & Exception_Message (E));
      Set_Exit_Status (Failure);
end QEC_Binary_CLI;
