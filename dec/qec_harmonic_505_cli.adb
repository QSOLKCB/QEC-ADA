-- SPDX-License-Identifier: MPL-2.0
with Ada.Text_IO; use Ada.Text_IO;
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Strings; use Ada.Strings;
with Ada.Strings.Fixed; use Ada.Strings.Fixed;
procedure Qec_Harmonic_505_Cli is
   subtype Sample is Integer range -32768 .. 32767;
   type Block is array (Natural range 0 .. 31) of Sample;
   type Bank is array (Natural range 0 .. 15) of Integer;
   Cosine : constant Bank := [1000, 924, 707, 383, 0, -383, -707, -924,
                             -1000, -924, -707, -383, 0, 383, 707, 924];
   type Score is range -2 ** 63 .. 2 ** 63 - 1;
   type Vector is array (Positive range 1 .. 8) of Score;
   type Result is record
      Code : Integer;
      Candidate : Integer;
      Residual : Score;
      Projections : Vector;
   end record;
   type Results is array (Positive range 1 .. 4096) of Result;
   Output : Results;
   function Image (N : Score) return String is (Trim (Score'Image (N), Both));
   function Read_Number (S : String; Pos : in out Natural;
                         Lo, Hi : Integer) return Integer is
      N : Integer := 0;
      Negative : Boolean := False;
      Start : Natural;
   begin
      if Pos <= S'Last and then S (Pos) = '-' then
         Negative := True;
         Pos := Pos + 1;
      end if;
      Start := Pos;
      while Pos <= S'Last and then S (Pos) in '0' .. '9' loop
         if Pos - Start >= 6 then raise Constraint_Error; end if;
         N := 10 * N + Character'Pos (S (Pos)) - Character'Pos ('0');
         Pos := Pos + 1;
      end loop;
      if Pos = Start or else (Pos - Start > 1 and then S (Start) = '0')
        or else (Negative and then N = 0)
      then raise Constraint_Error; end if;
      if Negative then N := -N; end if;
      if N < Lo or else N > Hi then raise Constraint_Error; end if;
      if Pos <= S'Last then
         if S (Pos) /= ' ' then raise Constraint_Error; end if;
         Pos := Pos + 1;
         if Pos > S'Last then raise Constraint_Error; end if;
      end if;
      return N;
   end Read_Number;
   function Line return String is
      S : String (1 .. 256);
      Last : Natural;
   begin
      Get_Line (S, Last);
      if Last = S'Last then raise Constraint_Error; end if;
      return S (1 .. Last);
   end Line;
   function Template (Symbol : Natural) return Block is
      B : Block;
      Value : Integer;
   begin
      for N in B'Range loop
         Value := 0;
         for H in 1 .. 4 loop
            Value := Value + Cosine ((H * (N + 4 * Symbol)) mod 16);
         end loop;
         B (N) := Value;
      end loop;
      return B;
   end Template;
   function Project (B : Block) return Vector is
      V : Vector := [others => 0];
   begin
      for H in 1 .. 4 loop
         for N in B'Range loop
            V (2 * H - 1) := V (2 * H - 1) + Score (B (N)) * Score (Cosine ((H * N) mod 16));
            V (2 * H) := V (2 * H) + Score (B (N)) * Score (Cosine ((H * N + 4) mod 16));
         end loop;
      end loop;
      return V;
   end Project;
   type Templates is array (Natural range 0 .. 3) of Vector;
   Reference : constant Templates := [Project (Template (0)), Project (Template (1)),
                                      Project (Template (2)), Project (Template (3))];
   function Distance (A, B : Vector; H : Positive) return Score is
     (abs (A (2 * H - 1) - B (2 * H - 1)) + abs (A (2 * H) - B (2 * H)));
   function Observe (B : Block) return Result is
      V : constant Vector := Project (B);
      type Choices is array (Positive range 1 .. 2) of Natural;
      C : Choices := [others => 0];
      Best, Second, D, Energy : Score;
      R : Result := (0, -1, -1, V);
      Expected : Block;
      H : Positive;
   begin
      for I in 1 .. 2 loop
         H := 2 * I - 1;
         Best := Score'Last; Second := Score'Last;
         for S in 0 .. 3 loop
            D := Distance (V, Reference (S), H);
            if D < Best then
               Second := Best; Best := D; C (I) := S;
            elsif D < Second then
               Second := D;
            end if;
         end loop;
         if Second - Best < 4_000_000 then R.Code := 1; return R; end if;
         if Best > 2_000_000 then R.Code := 2; return R; end if;
      end loop;
      R.Candidate := C (1);
      if C (1) /= C (2) then R.Code := 3; return R; end if;
      if Distance (V, Reference (C (1)), 2) > 2_000_000 then
         R.Code := 4; return R;
      end if;
      if Distance (V, Reference (C (1)), 4) > 2_000_000 then
         R.Code := 5; return R;
      end if;
      Expected := Template (C (1));
      Energy := 0;
      for N in B'Range loop
         D := Score (B (N)) - Score (Expected (N));
         Energy := Energy + D * D;
      end loop;
      R.Residual := Energy;
      if Energy > 720_000 then R.Code := 6; end if;
      return R;
   end Observe;
   Count : Natural;
begin
   if Argument_Count /= 0 then raise Constraint_Error; end if;
   declare
      S : constant String := Line;
      P : Natural := S'First;
      Rate, Period, Orders : Integer;
   begin
      Rate := Read_Number (S, P, 16000, 16000);
      Period := Read_Number (S, P, 16, 16);
      Orders := Read_Number (S, P, 4, 4);
      Count := Read_Number (S, P, 1, 4096);
      if P /= S'Last + 1 or else Rate / Period * Orders >= Rate / 2 then
         raise Constraint_Error;
      end if;
   end;
   for I in 1 .. Count loop
      declare
         S : constant String := Line;
         P : Natural := S'First;
         B : Block;
      begin
         for N in B'Range loop B (N) := Read_Number (S, P, Sample'First, Sample'Last); end loop;
         if P /= S'Last + 1 then raise Constraint_Error; end if;
         Output (I) := Observe (B);
      end;
   end loop;
   if not End_Of_File then raise Constraint_Error; end if;
   for I in 1 .. Count loop
      Put (Image (Score (Output (I).Code)) & " " & Image (Score (Output (I).Candidate)) &
           " " & Image (Output (I).Residual));
      for X of Output (I).Projections loop Put (" " & Image (X)); end loop;
      New_Line;
   end loop;
exception
   when others =>
      Put_Line (Standard_Error, "REFUSED: invalid PCM request");
      Set_Exit_Status (Failure);
end Qec_Harmonic_505_Cli;
