--  SPDX-License-Identifier: MPL-2.0
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Text_IO; use Ada.Text_IO;
with QEC_Shield; use QEC_Shield;

procedure QEC_Shield_CLI is
   function Number (S : String) return Wide is
      Start : constant Positive := S'First + Boolean'Pos (S (S'First) = '-');
   begin
      if Start > S'Last or else
        (for some C of S (Start .. S'Last) => C not in '0' .. '9')
      then
         raise Constraint_Error;
      end if;
      return Wide'Value (S);
   end Number;

   function Parse (Line : String) return Sample is
      V : Vector;
      J : Positive := Line'First;
      Start : Positive;
   begin
      for I in Axis loop
         Start := J;
         while J <= Line'Last and then Line (J) /= ' ' loop
            J := J + 1;
         end loop;
         V (I) := Number (Line (Start .. J - 1));
         if V (I) not in -16_384 .. 16_384 then
            raise Constraint_Error;
         end if;
         J := J + 1;
      end loop;
      if J /= Line'Last + 2 then
         raise Constraint_Error;
      end if;
      return V;
   end Parse;

   procedure Emit (V : Vector) is
   begin
      for K of V loop
         Put (" " & Wide'Image (K));
      end loop;
   end Emit;

   Buffer : String (1 .. 128);
   Last : Natural;
   History : State;
   Answer : Decision;
   Ahead : Horizon;
   Budget : Limit;
begin
   if Argument_Count /= 2 then
      raise Constraint_Error;
   end if;
   Ahead := Horizon (Number (Argument (1)));
   Budget := Number (Argument (2));
   loop
      begin
         Get_Line (Buffer, Last);
      exception
         when End_Error => exit;
      end;
      if Last = Buffer'Last then
         raise Constraint_Error;
      elsif Buffer (1 .. Last) = "-" then
         Clear (History);
         Answer := (Mode => Gap, others => <>);
      else
         Step (History, Parse (Buffer (1 .. Last)), Ahead, Budget, Answer);
      end if;
      Put (Status'Image (Answer.Mode) & Natural'Image (Answer.Frequency)
           & Wide'Image (Answer.Energy));
      Emit (Answer.Cosine);
      Emit (Answer.Sine);
      Emit (Answer.Prediction);
      Emit (Answer.Counter);
      Emit (Answer.Shield);
      Put_Line (Natural'Image (Answer.Choice));
   end loop;
exception
   when Constraint_Error =>
      Put_Line (Standard_Error, "invalid controller request");
      Set_Exit_Status (Failure);
end QEC_Shield_CLI;
