--  SPDX-License-Identifier: MPL-2.0
with Ada.Command_Line;
with Ada.Text_IO;
with QEC_E8; use QEC_E8;

procedure QEC_E8_CLI is
   function Parse (Line : String) return Observation is
      X : Observation;
      J : Positive := Line'First;
      Start : Positive;
   begin
      for I in Axis loop
         Start := J;
         if Line (J) = '-' then
            J := J + 1;
         end if;
         if Line (J) not in '0' .. '9' then
            raise Constraint_Error;
         end if;
         while J <= Line'Last and then Line (J) in '0' .. '9' loop
            J := J + 1;
         end loop;
         X (I) := Tick'Value (Line (Start .. J - 1));
         if I < Axis'Last then
            if Line (J) /= ' ' then
               raise Constraint_Error;
            end if;
            J := J + 1;
         end if;
      end loop;
      if J <= Line'Last then
         raise Constraint_Error;
      end if;
      return X;
   end Parse;

   Buffer : String (1 .. 128);
   Last   : Natural;
begin
   if Ada.Command_Line.Argument_Count /= 0 then
      raise Constraint_Error;
   end if;
   loop
      begin
         Ada.Text_IO.Get_Line (Buffer, Last);
      exception
         when Ada.Text_IO.End_Error =>
            exit;
      end;
      if Last = Buffer'Last then
         raise Constraint_Error;
      end if;
      declare
         Answer : constant Result := Nearest (Parse (Buffer (1 .. Last)));
      begin
         Ada.Text_IO.Put (Natural'Image (Answer.Squared));
         for K of Answer.Location loop
            Ada.Text_IO.Put (" " & Integer'Image (K));
         end loop;
         Ada.Text_IO.New_Line;
      end;
   end loop;
exception
   when Constraint_Error =>
      Ada.Text_IO.Put_Line (Ada.Text_IO.Standard_Error, "invalid E8 request");
      Ada.Command_Line.Set_Exit_Status (Ada.Command_Line.Failure);
end QEC_E8_CLI;
