-- SPDX-License-Identifier: MPL-2.0
-- Generated from frozen dec/qec_bp_cli.adb; verify with qada_opt_workers.py.
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Text_IO; use Ada.Text_IO;
procedure QEC_BP_Batch is
   procedure Run_One is
      Max_V : constant := 256;
      Max_C : constant := 128;
      Max_E : constant := 2048;
      Cap : constant := 63;
      Inf : constant := 1_000_000;
      subtype Symbol is Natural range 0 .. 2;
      type Cost is array (Symbol) of Natural;
      type Messages is array (Positive range <>) of Cost;
      type Numbers is array (Positive range <>) of Natural;
      type Work_Array is array (Natural range <>) of Cost;
      P, N, M, Rounds : Positive;
      Reuse : Boolean;
      E : Natural := 0;
      First, Last : Numbers (1 .. Max_C) := (others => 0);
      Head : Numbers (1 .. Max_V) := (others => 0);
      Next_E, Var, Coeff : Numbers (1 .. Max_E) := (others => 0);
      Target : Numbers (1 .. Max_C) := (others => 0);
      Prior : Messages (1 .. Max_V) := (others => (others => 0));
      V2C, C2V, Previous : Messages (1 .. Max_E) :=
        (others => (others => 0));
      Cached : array (1 .. Max_C) of Boolean := (others => False);
      Hard : Numbers (1 .. Max_V) := (others => 0);
      Hits, Misses, Work : Natural := 0;
      Prefix, Suffix : Work_Array (0 .. Max_V) :=
        (others => (others => Inf));
      Buffer : String (1 .. 1025);
      Length : Natural;

      function Number (S : String; Limit : Natural) return Natural is
         V : Natural := 0;
      begin
         if S'Length not in 1 .. 4 then
            raise Constraint_Error;
         end if;
         for C of S loop
            if C not in '0' .. '9' then
               raise Constraint_Error;
            end if;
            V := 10 * V + Character'Pos (C) - Character'Pos ('0');
         end loop;
         if V > Limit then
            raise Constraint_Error;
         end if;
         return V;
      end Number;

      procedure Read_Line (Width : Natural) is
      begin
         Get_Line (Buffer, Length);
         if Length /= Width then
            raise Constraint_Error;
         end if;
         for I in 1 .. Length loop
            if Buffer (I) not in '0' .. '9' then
               raise Constraint_Error;
            end if;
         end loop;
      end Read_Line;

      function Digit (I : Positive) return Natural is
        (Character'Pos (Buffer (I)) - Character'Pos ('0'));

      function Norm (A : Cost) return Cost is
         Low : Natural := Inf;
         B : Cost := (others => 0);
      begin
         for X in 0 .. P - 1 loop
            Low := Natural'Min (Low, A (X));
         end loop;
         if Low = Inf then
            raise Program_Error with "empty message domain";
         end if;
         for X in 0 .. P - 1 loop
            B (X) := Natural'Min (Cap, A (X) - Low);
         end loop;
         return B;
      end Norm;

      function Extend (A, B : Cost; K : Positive) return Cost is
         C : Cost := (others => Inf);
         R : Natural;
      begin
         for X in 0 .. P - 1 loop
            for Y in 0 .. P - 1 loop
               Work := Work + 1;
               if A (X) /= Inf then
                  R := (X + K * Y) mod P;
                  C (R) := Natural'Min (C (R), A (X) + B (Y));
               end if;
            end loop;
         end loop;
         return C;
      end Extend;

      procedure Check_Update (C : Positive) is
         D : constant Natural := Last (C) - First (C) + 1;
         Same : Boolean := Cached (C);
         K : Positive;
         A : Cost;
         R : Natural;
      begin
         if D = 0 then
            return;
         end if;
         if Reuse and Same then
            for I in First (C) .. Last (C) loop
               if V2C (I) /= Previous (I) then
                  Same := False;
               end if;
            end loop;
         else
            Same := False;
         end if;
         if Same then
            Hits := Hits + 1;
            return;
         end if;
         Misses := Misses + 1;
         Prefix (0) := (0, Inf, Inf);
         Suffix (D) := (0, Inf, Inf);
         for J in 1 .. D loop
            K := First (C) + J - 1;
            Prefix (J) := Extend (Prefix (J - 1), V2C (K), Coeff (K));
         end loop;
         for J in reverse 1 .. D loop
            K := First (C) + J - 1;
            Suffix (J - 1) := Extend (Suffix (J), V2C (K), Coeff (K));
         end loop;
         for J in 1 .. D loop
            K := First (C) + J - 1;
            A := (others => Inf);
            for X in 0 .. P - 1 loop
               for Y in 0 .. P - 1 loop
                  Work := Work + 1;
                  if Prefix (J - 1)(X) /= Inf and Suffix (J)(Y) /= Inf then
                     R := (X + Y) mod P;
                     A (R) := Natural'Min (A (R),
                       Prefix (J - 1)(X) + Suffix (J)(Y));
                  end if;
               end loop;
            end loop;
            declare
               B : Cost := (others => 0);
            begin
               for X in 0 .. P - 1 loop
                  B (X) := A ((Integer (Target (C)) -
                    Integer (Coeff (K) * X)) mod P);
               end loop;
               C2V (K) := Norm (B);
            end;
            if Reuse then
               Previous (K) := V2C (K);
            end if;
         end loop;
         if Reuse then
            Cached (C) := True;
         end if;
      end Check_Update;

      procedure Beliefs (Update : Boolean) is
         Total, A : Cost;
         K : Natural;
      begin
         for V in 1 .. N loop
            Total := Prior (V);
            K := Head (V);
            while K /= 0 loop
               for X in 0 .. P - 1 loop
                  Total (X) := Total (X) + C2V (K)(X);
               end loop;
               K := Next_E (K);
            end loop;
            Hard (V) := 0;
            for X in 1 .. P - 1 loop
               if Total (X) < Total (Hard (V)) then
                  Hard (V) := X;
               end if;
            end loop;
            if Update then
               K := Head (V);
               while K /= 0 loop
                  A := (others => 0);
                  for X in 0 .. P - 1 loop
                     A (X) := Total (X) - C2V (K)(X);
                  end loop;
                  V2C (K) := Norm (A);
                  K := Next_E (K);
               end loop;
            end if;
         end loop;
      end Beliefs;

      function Satisfied return Boolean is
         Sum : Natural;
      begin
         for C in 1 .. M loop
            Sum := 0;
            for K in First (C) .. Last (C) loop
               Sum := (Sum + Coeff (K) * Hard (Var (K))) mod P;
            end loop;
            if Sum /= Target (C) then
               return False;
            end if;
         end loop;
         return True;
      end Satisfied;

      procedure Put_Digit (X : Natural) is
      begin
         Put (Character'Val (Character'Pos ('0') + X));
      end Put_Digit;

      procedure Put_Messages (A : Messages) is
      begin
         Put ("M");
         for I in 1 .. E loop
            for X in 0 .. P - 1 loop
               Put_Digit (A (I)(X) / 10);
               Put_Digit (A (I)(X) mod 10);
            end loop;
         end loop;
         New_Line;
      end Put_Messages;

      procedure Trace (Round : Natural) is
      begin
         Put ("R" & Natural'Image (Round) & " ");
         for V in 1 .. N loop
            Put_Digit (Hard (V));
         end loop;
         New_Line;
         Put_Messages (V2C);
         Put_Messages (C2V);
      end Trace;

      procedure Finish (Round : Natural; Solved : Boolean) is
      begin
         Put_Line ("END " & (if Solved then "FOUND" else "UNRESOLVED") &
           Natural'Image (Round) & Natural'Image (Hits) &
           Natural'Image (Misses) & Natural'Image (Work));
      end Finish;
   begin
      P := Number (Argument (1), 3);
      if P < 2 then
         raise Constraint_Error;
      end if;
      N := Number (Argument (2), Max_V);
      M := Number (Argument (3), Max_C);
      Rounds := Number (Argument (4), 32);
      if Argument (5) not in "native" | "reuse" then
         raise Constraint_Error;
      end if;
      Reuse := Argument (5) = "reuse";
      for C in 1 .. M loop
         First (C) := E + 1;
         Read_Line (N);
         for V in 1 .. N loop
            if Digit (V) >= P then
               raise Constraint_Error;
            elsif Digit (V) /= 0 then
               if E = Max_E then
                  raise Constraint_Error;
               end if;
               E := E + 1;
               Var (E) := V;
               Coeff (E) := Digit (V);
               Next_E (E) := Head (V);
               Head (V) := E;
            end if;
         end loop;
         Last (C) := E;
      end loop;
      Read_Line (M);
      for C in 1 .. M loop
         Target (C) := Digit (C);
         if Target (C) >= P then
            raise Constraint_Error;
         end if;
      end loop;
      for V in 1 .. N loop
         Read_Line (2 * P);
         declare
            Low : Natural := 32;
         begin
            for X in 0 .. P - 1 loop
               Prior (V)(X) := 10 * Digit (2 * X + 1) + Digit (2 * X + 2);
               if Prior (V)(X) > 31 then
                  raise Constraint_Error;
               end if;
               Low := Natural'Min (Low, Prior (V)(X));
            end loop;
            if Low /= 0 then
               raise Constraint_Error;
            end if;
         end;
      end loop;
      for K in 1 .. E loop
         V2C (K) := Prior (Var (K));
      end loop;
      Beliefs (False);
      Trace (0);
      if Satisfied then
         Finish (0, True);
         return;
      end if;
      for Round in 1 .. Rounds loop
         for C in 1 .. M loop
            Check_Update (C);
         end loop;
         Beliefs (True);
         Trace (Round);
         if Satisfied then
            Finish (Round, True);
            return;
         end if;
      end loop;
      Finish (Rounds, False);
   end Run_One;
   Count : Natural := 0;
begin
   if Argument_Count /= 6 or else Argument (6)'Length not in 1 .. 2 then
      raise Constraint_Error;
   end if;
   for C of Argument (6) loop
      if C not in '0' .. '9' then
         raise Constraint_Error;
      end if;
      Count := 10 * Count + Character'Pos (C) - Character'Pos ('0');
   end loop;
   if Count not in 1 .. 64 then
      raise Constraint_Error;
   end if;
   for I in 1 .. Count loop
      Run_One;
   end loop;
   if not End_Of_File then
      raise Constraint_Error;
   end if;
exception
   when Constraint_Error | End_Error =>
      Put_Line (Standard_Error, "invalid bounded batch request");
      Set_Exit_Status (Failure);
end QEC_BP_Batch;
