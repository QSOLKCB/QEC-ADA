-- SPDX-License-Identifier: MPL-2.0
-- Isolated batch laboratory, not a production decoder or fault injector.
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Text_IO; use Ada.Text_IO;
with QEC_Proof_Kernel;
with QEC_Gate_Step;
with QEC_Toric;
with QEC_Strowger;
with QEC_Recovery_Gate;
procedure QEC_Fault_Lab is
   package K renames QEC_Proof_Kernel;
   package G renames QEC_Gate_Step;
   package T renames QEC_Toric;
   package R renames QEC_Strowger;
   package A renames QEC_Recovery_Gate;
   use type T.Vector;
   use type A.State;
   Model : constant T.Prepared := T.Prepare (2, 2);
   Max_Lines : constant := 20_000;

   function Digit (C : Character) return Integer is
   begin
      if C not in '0' .. '2' then
         raise Constraint_Error with "invalid trit";
      end if;
      return Character'Pos (C) - Character'Pos ('0');
   end Digit;

   function Image (D : Integer) return Character is
     (Character'Val (Character'Pos ('0') + D));

   procedure Evaluate (S : String; Scalar : Boolean) is
      X, Z : T.Vector (1 .. 8);
      Bank : R.Bank;
      P, Q : G.Pair_State;
      V : T.Vector (1 .. 8);
      W : G.Weight;
      Slot : Natural;
      Output : String (1 .. 22) := (others => '0');
   begin
      if S'Length /= 16 then
         raise Constraint_Error with "expected sixteen trits";
      end if;
      for J in 1 .. 8 loop
         X (J) := T.Trit (Digit (S (J)));
         Z (J) := T.Trit (Digit (S (8 + J)));
      end loop;
      Output (1) := Image (K.Add (Digit (S (1)), Digit (S (2))));
      Output (2) := Image (K.Eliminate
        (Digit (S (1)), Digit (S (2)), Digit (S (3))));
      P := (XC => Digit (S (1)), ZC => Digit (S (2)),
            XT => Digit (S (3)), ZT => Digit (S (4)));
      W := 1 + Digit (S (5)) mod 2;
      Q := G.Apply_SUM (P, W);
      Output (3 .. 6) :=
        Image (Q.XC) & Image (Q.ZC) & Image (Q.XT) & Image (Q.ZT);
      if Scalar then
         V := T.Scalar_Syndrome (Model, X, Z);
      else
         V := T.OPT_Syndrome (Model, X, Z);
         if V /= T.Cached_Syndrome (Model, X, Z) then
            raise Program_Error with "cached/OPT mismatch";
         end if;
      end if;
      for J in 1 .. 8 loop
         Output (6 + J) := Image (Integer (V (J)));
      end loop;
      for J in R.Slot_Index loop
         Bank (J) := R.Contact_State'Val (Digit (S (J)));
      end loop;
      Slot := R.First_Free (Bank);
      if Slot /= 0 then
         Output (14 + Slot) := '1';
      end if;
      -- Synthetic serialized metadata field, not an actual receipt.
      Output (19 .. 22) := S (1 .. 4);
      Put_Line (Output);
   end Evaluate;

   procedure Admit (S : String) is
      Initial_Match, Checkpoint_OK, Retry_Match : Boolean;
      Current : A.State;
      Attempts : Natural := 0;
      Full_Match : Boolean;
   begin
      if S'Length /= 3 then
         raise Constraint_Error with "expected three flags";
      end if;
      for C of S loop
         if C not in '0' .. '1' then
            raise Constraint_Error with "invalid flag";
         end if;
      end loop;
      Initial_Match := S (1) = '1';
      Checkpoint_OK := S (2) = '1';
      Retry_Match := S (3) = '1';
      Current := A.Step (A.Valid, Checkpoint_OK, Initial_Match);
      Put (A.State'Image (Current));
      Full_Match := Initial_Match;
      if Current = A.Suspect then
         Current := A.Step (Current, Checkpoint_OK, False);
         Put (" " & A.State'Image (Current));
         if Current = A.Recovering then
            Attempts := 1;
            Full_Match := Retry_Match;
            Current := A.Step (Current, Checkpoint_OK, Retry_Match);
            Put (" " & A.State'Image (Current));
         end if;
      end if;
      Put_Line (Natural'Image (Attempts) & " " &
                Boolean'Image (A.Publish (Current, Full_Match)));
   end Admit;

   procedure Run is
      Mode : constant String := Argument (1);
      Line : String (1 .. 17);
      Last : Natural;
      Count : Natural := 0;
   begin
      if Mode /= "initial" and Mode /= "retry" and Mode /= "gate" then
         raise Constraint_Error with "unsupported laboratory mode";
      end if;
      while not End_Of_File loop
         if Count = Max_Lines then
            raise Constraint_Error with "batch limit";
         end if;
         Get_Line (Line, Last);
         if Last = Line'Last then
            raise Constraint_Error with "line too long";
         end if;
         Count := Count + 1;
         if Mode = "gate" then
            Admit (Line (1 .. Last));
         else
            Evaluate (Line (1 .. Last), Mode = "retry");
         end if;
      end loop;
   end Run;
begin
   if Argument_Count /= 1 then
      raise Constraint_Error;
   end if;
   Run;
exception
   when Constraint_Error =>
      Put_Line (Standard_Error, "invalid fault laboratory input");
      Set_Exit_Status (Failure);
end QEC_Fault_Lab;
