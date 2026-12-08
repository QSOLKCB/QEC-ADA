-- SPDX-License-Identifier: MPL-2.0
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Text_IO; use Ada.Text_IO;
with Ada.Strings; use Ada.Strings;
with Ada.Strings.Fixed; use Ada.Strings.Fixed;
with Qec_Ququart_Oracle; use Qec_Ququart_Oracle;
procedure Qec_Adaptive_507_Cli is
   type Class_Id is mod 4096;
   type Mass is range 0 .. 2 ** 63 - 1;
   type Distribution is array (Class_Id) of Mass;
   type Representatives is array (Class_Id) of Integer;
   type Symbols is array (Natural range 0 .. 4, Natural range 0 .. 15) of Class_Id;
   function Img (N : Mass) return String is (Trim (Mass'Image (N), Both));
   function Parity (E : Pattern) return Natural is
      X : Pattern := E;
      P : Natural := 0;
   begin
      while X /= 0 loop
         P := 1 - P; X := X and (X - 1);
      end loop;
      return P;
   end Parity;
   function Class_Of (E : Pattern) return Class_Id is
     (Class_Id (16 * Natural (Measure (E)) + Parity (E and 31) +
      2 * Parity ((E / 32) and 31) + 4 * Parity ((E / 1024) and 31) +
      8 * Parity ((E / 32768) and 31)));
   function Local (S, L : Natural) return Pattern is
      X : constant Natural := L mod 4;
      Z : constant Natural := L / 4;
   begin
      return Pattern ((X / 2) * 2 ** S + (Z / 2) * 2 ** (S + 5) +
                       (X mod 2) * 2 ** (S + 10) + (Z mod 2) * 2 ** (S + 15));
   end Local;
   function Build return Symbols is
      R : Symbols;
   begin
      for S in 0 .. 4 loop
         for L in 0 .. 15 loop R (S, L) := Class_Of (Local (S,L)); end loop;
      end loop;
      return R;
   end Build;
   K : constant Symbols := Build;
   function Reps return Representatives is
      R : Representatives := [others => -1];
      C : Class_Id;
   begin
      for E in Pattern loop
         C := Class_Of (E);
         if R (C) = -1 then R (C) := Integer (E); end if;
      end loop;
      return R;
   end Reps;
   R : constant Representatives := Reps;
   function Prior (Profile, L : Natural) return Mass is
     (if L = 0 then 30 elsif Profile = 1 and then L mod 4 = 0 then 6 else 1);
   function Static (Profile : Natural) return Distribution is
      A, B : Distribution := [others => 0];
   begin
      A (0) := 1;
      for S in 0 .. 4 loop
         B := [others => 0];
         for C in Class_Id loop
            for L in 0 .. 15 loop
               B (C xor K (S,L)) := B (C xor K (S,L)) + A (C) * Prior (Profile,L);
            end loop;
         end loop;
         A := B;
      end loop;
      return A;
   end Static;
   function Transition (Profile : Natural) return Distribution is
      A : Distribution := [others => 0];
      C : Class_Id;
      J : Natural;
   begin
      A (0) := 90;
      for S in 0 .. 4 loop
         for L in 1 .. 15 loop
            C := K (S,L);
            A (C) := A (C) + (if Profile = 1 and then L mod 4 = 0 then 4 else 1);
            if Profile >= 2 then
               J := (S + (if Profile = 2 then 1 else 2)) mod 5;
               C := K (S,L) xor K (J,L);
               A (C) := A (C) + 2;
            end if;
         end loop;
      end loop;
      return A;
   end Transition;
   function Bits (S : Syndrome) return Natural is
      X : Syndrome := S;
      N : Natural := 0;
   begin
      while X /= 0 loop N := N + 1; X := X and (X - 1); end loop;
      return N;
   end Bits;
   function History (Profile : Natural; O1, O2 : Syndrome;
                     Use_History : Boolean) return Distribution is
      T : constant Distribution := Transition (Profile);
      A, B : Distribution := [others => 0];
      O : Syndrome;
   begin
      A (0) := 1;
      for Round in 1 .. 3 loop
         B := [others => 0];
         for D in Class_Id loop
            if T (D) /= 0 then
               for C in Class_Id loop
                  B (C xor D) := B (C xor D) + A (C) * T (D);
               end loop;
            end if;
         end loop;
         if Use_History and then Round < 3 then
            O := (if Round = 1 then O1 else O2);
            for C in Class_Id loop
               B (C) := B (C) * 2 ** (8 - Bits (Syndrome (C / 16) xor O));
            end loop;
         end if;
         A := B;
      end loop;
      return A;
   end History;
   function N (S : String; Max : Natural) return Natural is
      V : Natural := 0;
   begin
      if S'Length = 0 or else S'Length > 3 or else
        (S'Length > 1 and then S (S'First) = '0') then raise Constraint_Error; end if;
      for C of S loop
         if C not in '0' .. '9' then raise Constraint_Error; end if;
         V := V * 10 + Character'Pos (C) - Character'Pos ('0');
      end loop;
      if V > Max then raise Constraint_Error; end if;
      return V;
   end N;
   procedure Emit (A : Distribution; S : Natural) is
      C : Class_Id;
   begin
      for L in 0 .. 15 loop
         C := Class_Id (16*S+L);
         Put_Line (Img (Mass (C)) & " " & Img (Mass (R(C))) & " " & Img (A(C)));
      end loop;
   end Emit;
   function Select_Class (A : Distribution; S : Natural) return Integer is
      Best : Mass := 0;
      Selected : Integer := -1;
   begin
      for L in 0 .. 15 loop
         declare
            C : constant Class_Id := Class_Id (16*S+L);
         begin
            if A(C) > Best then
               Best := A(C); Selected := Integer(C);
            elsif A(C) = Best then
               Selected := -1;
            end if;
         end;
      end loop;
      return Selected;
   end Select_Class;
   P : Natural;
begin
   if Argument_Count = 2 and then Argument (1) = "static" then
      P := N (Argument (2),1);
      declare A : constant Distribution := Static(P); begin
         for S in 0 .. 255 loop Emit (A,S); end loop;
      end;
   elsif Argument_Count = 2 and then Argument (1) = "policy" then
      P := N (Argument (2),1);
      declare
         A : constant Distribution := Static(P);
      begin
         for S in 0 .. 255 loop
            declare C : constant Integer := Select_Class(A,S); begin
               Put_Line (Img(Mass(S)) & " " & Trim(Integer'Image(C),Both) &
                  " " & Trim(Integer'Image(if C < 0 then -1 else R(Class_Id(C))),Both));
            end;
         end loop;
      end;
   elsif Argument_Count = 4 and then Argument (1) = "query" then
      P := N (Argument (2),1);
      declare
         S : constant Natural := N (Argument (3),255);
         Admission : constant Natural := N (Argument (4),3);
         C : constant Integer := (if Admission = 0 then Select_Class(Static(P),S) else -1);
      begin
         Put_Line (Trim(Integer'Image(C),Both));
      end;
   elsif Argument_Count = 5 and then Argument (1) = "history" then
      P := N (Argument (2),3);
      declare
         O1 : constant Syndrome := Syndrome (N (Argument (3),255));
         O2 : constant Syndrome := Syndrome (N (Argument (4),255));
         S : constant Natural := N (Argument (5),255);
      begin
         Emit (History (P,O1,O2,False),S);
         Emit (History (P,O1,O2,True),S);
      end;
   else
      raise Constraint_Error;
   end if;
exception
   when others =>
      Put_Line (Standard_Error,"REFUSED: invalid adaptive request");
      Set_Exit_Status (Failure);
end Qec_Adaptive_507_Cli;
