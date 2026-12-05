-- SPDX-License-Identifier: MPL-2.0
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Exceptions; use Ada.Exceptions;
with Ada.Text_IO; use Ada.Text_IO;
with QEC_GF3;
with QEC_Linear_GF3; use QEC_Linear_GF3;
with QEC_Finite_Circuit; use QEC_Finite_Circuit;
procedure QEC_Algebra is
   function Parse (S : String; N : Positive) return Vector is
      V : Vector (1 .. N);
   begin
      if S'Length /= N then
         raise Constraint_Error with "wrong vector width";
      end if;
      for I in V'Range loop
         if S (S'First + I - 1) not in '0' .. '2' then
            raise Constraint_Error with "invalid trit";
         end if;
         V (I) := QEC_GF3.Trit
           (Character'Pos (S (S'First + I - 1)) - Character'Pos ('0'));
      end loop;
      return V;
   end Parse;

   function Encoded (V : Vector) return String is
      S : String (1 .. V'Length);
   begin
      for I in S'Range loop
         S (I) := Character'Val (Character'Pos ('0') +
                                  Integer (V (V'First + I - 1)));
      end loop;
      return S;
   end Encoded;

   function Number (I : Positive) return Integer is
      S : constant String := Argument (I);
      First : Positive := S'First;
   begin
      -- Integer'Value accepts based literals and whitespace; reject them.
      if S'Length not in 1 .. 3 then
         raise Constraint_Error with "invalid integer";
      end if;
      if S (First) = '-' then
         First := First + 1;
      end if;
      if First > S'Last then
         raise Constraint_Error with "invalid integer";
      end if;
      for J in First .. S'Last loop
         if S (J) not in '0' .. '9' then
            raise Constraint_Error with "invalid integer";
         end if;
      end loop;
      return Integer'Value (S);
   end Number;

   function Bounded_Number
     (I : Positive; Low, High : Integer; Name : String) return Integer is
      V : constant Integer := Number (I);
   begin
      if V not in Low .. High then
         raise Constraint_Error with Name & " out of range";
      end if;
      return V;
   end Bounded_Number;

   procedure Linear (Membership : Boolean) is
      N : constant Positive := Bounded_Number (2, 1, Max_Width, "matrix width");
      Start : constant Positive := (if Membership then 4 else 3);
      Rows : constant Integer := Argument_Count - Start + 1;
   begin
      if N > Max_Width or else Rows not in 0 .. Max_Width then
         raise Constraint_Error with "matrix capacity";
      end if;
      declare
         A : Matrix (1 .. Rows, 1 .. N);
      begin
         for I in A'Range (1) loop
            declare
               V : constant Vector := Parse (Argument (Start + I - 1), N);
            begin
               for J in V'Range loop
                  A (I, J) := V (J);
               end loop;
            end;
         end loop;
         if Membership then
            Put_Line (Boolean'Image (In_Row_Space (A, Parse (Argument (3), N))));
         else
            Put_Line (Natural'Image (Rank (A)));
         end if;
      end;
   end Linear;

   procedure Circuit_Action is
      LX : constant Period := Bounded_Number (2, 1, Max_Period, "LX");
      LY : constant Period := Bounded_Number (3, 1, Max_Period, "LY");
      Species : constant Species_Count :=
        Bounded_Number (4, 1, Max_Species, "species count");
      N : constant Positive := LX * LY * Species;
      Backward : constant Boolean := Argument (5) = "inverse";
      Gates : Circuit (1 .. Max_Gates);
      Count : Natural := 0;
      I : Positive := 6;
      X, Z : Vector (1 .. N);
   begin
      if not Backward and then Argument (5) /= "forward" then
         raise Constraint_Error with "invalid direction";
      end if;
      while I <= Argument_Count loop
         if Count = Max_Gates then
            raise Constraint_Error with "gate capacity";
         end if;
         Count := Count + 1;
         if Argument (I) = "sum" and then I + 5 <= Argument_Count then
            Gates (Count) :=
              Make_SUM
                (Bounded_Number (I + 1, 0, Species - 1, "control species"),
                 Bounded_Number (I + 2, 0, Species - 1, "target species"),
                 Bounded_Number (I + 3, -Max_Period, Max_Period, "DX"),
                 Bounded_Number (I + 4, -Max_Period, Max_Period, "DY"),
                 Bounded_Number (I + 5, 1, 2, "SUM weight"));
            I := I + 6;
         elsif Argument (I) = "swap" and then I + 2 <= Argument_Count then
            Gates (Count) :=
              Make_SWAP
                (Bounded_Number (I + 1, 0, Species - 1, "left species"),
                 Bounded_Number (I + 2, 0, Species - 1, "right species"));
            I := I + 3;
         else
            raise Constraint_Error with "invalid gate arguments";
         end if;
      end loop;
      -- Validate even identity and invalid circuits before emitting output.
      -- Columns are emitted X then Z, one line per canonical basis vector.
      X := (others => 0);
      Z := (others => 0);
      Replay (LX, LY, Species, Gates (1 .. Count), Backward, X, Z);
      for Component in 1 .. 2 loop
         for J in 1 .. N loop
            X := (others => 0);
            Z := (others => 0);
            if Component = 1 then
               X (J) := 1;
            else
               Z (J) := 1;
            end if;
            Replay (LX, LY, Species, Gates (1 .. Count), Backward, X, Z);
            Put_Line (Encoded (X) & Encoded (Z));
         end loop;
      end loop;
   end Circuit_Action;

   procedure Gate_Selftest is
      use type QEC_Linear_GF3.Vector;
      X : Vector (1 .. 2) := (1, 2);
      Z : Vector (1 .. 2) := (0, 1);
      Before_X : constant Vector := X;
      Before_Z : constant Vector := Z;
      Gates : Circuit (1 .. 2);
      Rejected : Boolean := False;
   begin
      Gates (1) := Make_SWAP (0, 1);
      -- A valid first gate followed by a default slot must be rejected
      -- before either vector is mutated, in both directions.
      for Backward in Boolean loop
         Rejected := False;
         begin
            Replay (1, 1, 2, Gates, Backward, X, Z);
         exception
            when E : Constraint_Error =>
               Rejected := Exception_Message (E) = "uninitialized gate";
         end;
         if not Rejected or else X /= Before_X or else Z /= Before_Z then
            raise Program_Error with "uninitialized gate admission regression";
         end if;
      end loop;
      Replay (1, 1, 2, Gates (1 .. 1), False, X, Z);
      if X /= Vector'(2, 1) or else Z /= Vector'(1, 0) then
         raise Program_Error with "constructed SWAP regression";
      end if;
      Replay (1, 1, 2, Gates (1 .. 1), True, X, Z);
      if X /= Before_X or else Z /= Before_Z then
         raise Program_Error with "constructed SWAP inverse regression";
      end if;
      Put_Line ("PASS gate construction and uninitialized slot rejection");
   end Gate_Selftest;
begin
   if Argument_Count = 1 and then Argument (1) = "selftest-gates" then
      Gate_Selftest;
   elsif Argument_Count >= 2 and then Argument (1) = "rank" then
      Linear (False);
   elsif Argument_Count >= 3 and then Argument (1) = "contains" then
      Linear (True);
   elsif Argument_Count >= 5 and then Argument (1) = "circuit" then
      Circuit_Action;
   else
      raise Constraint_Error with "usage: rank N ROW... | contains N V ROW... | circuit LX LY SPECIES forward|inverse [sum C T DX DY W | swap A B]...";
   end if;
exception
   when E : Constraint_Error =>
      Put_Line (Standard_Error, "invalid algebra input: " & Exception_Message (E));
      Set_Exit_Status (Failure);
end QEC_Algebra;
