-- SPDX-License-Identifier: MPL-2.0
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Text_IO; use Ada.Text_IO;
with QEC_Zero_Router; use QEC_Zero_Router;
with QEC_Tomo;
procedure QEC_Zero_Router_CLI is
   procedure Write_Vector (X : D.Element) is
   begin
      for I in D.Channel loop
         Put (Long_Long_Integer'Image (X (I)));
         Put (" ");
      end loop;
      New_Line;
   end Write_Vector;
   procedure Graph_Probe is
      Inv : constant Inventory := Prepare;
   begin
      for I in Label loop
         Write_Vector (Inv.Elements (I));
      end loop;
      for I in Label loop
         for J in Label loop
            Put (Boolean'Image (Inv.Zero (I, J)) & " " &
                 Boolean'Image (Inv.Disjoint (I, J)) & " ");
            Write_Vector (D.Multiply (Inv.Elements (I), Inv.Elements (J)));
         end loop;
      end loop;
   end Graph_Probe;
   procedure Witness is
      X : D.Element := D.Basis (0);
      Y : D.Element := D.Basis (2);
      Z : constant D.Element := D.Basis (4);
   begin
      X (9) := 1;
      Y (11) := -1;
      Write_Vector (D.Multiply (X, Y));
      Write_Vector (D.Multiply (Y, X));
      Write_Vector (D.Multiply (D.Multiply (X, Y), Z));
      Write_Vector (D.Multiply (X, D.Multiply (Y, Z)));
      Write_Vector (D.Multiply (D.Basis (1), D.Basis (2)));
   end Witness;
   function Digit (C : Character) return Natural is
   begin
      if C not in '0' .. '9' then
         raise Constraint_Error;
      end if;
      return Character'Pos (C) - Character'Pos ('0');
   end Digit;
   procedure Sessions (Mode : Policy) is
      Inv : constant Inventory := Prepare;
      Line : String (1 .. 577);
      Last : Natural;
      Batch : Natural := 0;
      Input : Jobs;
      Output : Results;
      Stats : Summary;
   begin
      while not End_Of_File loop
         if Batch >= 128 then
            raise Constraint_Error with "batch bound";
         end if;
         Get_Line (Line, Last);
         if Last /= 576 then
            raise Constraint_Error with "expected eight 72-character jobs";
         end if;
         for I in Job_Index loop
            declare
               P : constant Positive := I * 72 + 1;
               Data : constant H.Payload := Line (P + 8 .. P + 71);
            begin
               for C of Data loop
                  if C not in '0' .. '2' then
                     raise Constraint_Error with "invalid trit";
                  end if;
               end loop;
               Input (I) := (Source => 10 * Digit (Line (P)) + Digit (Line (P + 1)),
                 Target => 10 * Digit (Line (P + 2)) + Digit (Line (P + 3)),
                 Kind => 10 * Digit (Line (P + 4)) + Digit (Line (P + 5)),
                 Bank => Digit (Line (P + 6)), Service => Digit (Line (P + 7)),
                 Data => Data);
            end;
         end loop;
         Schedule (Input, Batch, Mode, Inv, Output, Stats);
         for I in Job_Index loop
            declare
               R : constant H.Route := Output (I).Path;
            begin
               Put (Natural'Image (Output (I).Start_Tick) &
                    Natural'Image (Output (I).End_Tick) &
                    Natural'Image (R.Cost) & Natural'Image (R.Explored) &
                    Natural'Image (R.Length));
               for J in 1 .. R.Length loop
                  Put (H.Channel'Image (R.Nodes (J)));
               end loop;
               New_Line;
            end;
         end loop;
         Put_Line (Natural'Image (Stats.Searches) & Natural'Image (Stats.Explored) &
           Natural'Image (Stats.Blocked_Proposals) & Natural'Image (Stats.Peak_Active) &
           Natural'Image (Stats.Peak_Use) & Natural'Image (Stats.Final_Use) &
           Natural'Image (Stats.Leakage) & Natural'Image (Stats.Debt));
         Batch := Batch + 1;
      end loop;
   end Sessions;
   procedure Observe is
      Line : String (1 .. 65);
      Last, Count : Natural := 0;
      X : QEC_Tomo.Vector;
   begin
      while not End_Of_File loop
         if Count >= 20_000 then
            raise Constraint_Error;
         end if;
         Get_Line (Line, Last);
         if Last /= 64 then
            raise Constraint_Error;
         end if;
         for I in QEC_Tomo.Channel loop
            X (I) := Digit (Line (I + 1));
         end loop;
         Put_Line (QEC_Tomo.Key'Image (QEC_Tomo.Signature (X, QEC_Tomo.Quadratic)));
         Count := Count + 1;
      end loop;
   end Observe;
begin
   if Argument_Count /= 1 then
      raise Constraint_Error;
   end if;
   declare
      Mode : constant String := Argument (1);
   begin
      if Mode = "graph" then
         Graph_Probe;
      elsif Mode = "witness" then
         Witness;
      elsif Mode = "observe" then
         Observe;
      else
         Sessions (Policy'Value (Mode));
      end if;
   end;
exception
   when Constraint_Error =>
      Put_Line (Standard_Error, "invalid zero-router input");
      Set_Exit_Status (Failure);
end QEC_Zero_Router_CLI;
