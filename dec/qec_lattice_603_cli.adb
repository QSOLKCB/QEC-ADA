-- SPDX-License-Identifier: MPL-2.0
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Text_IO; use Ada.Text_IO;
with Qec_Lattice_603; use Qec_Lattice_603;
with Qec_Four_State;
procedure Qec_Lattice_603_Cli is
   use type Qec_Four_State.Word;
   Hex_Chars : constant String := "0123456789abcdef";
   function Decimal (S : String) return Natural is
      N : Natural := 0;
   begin
      if S'Length = 0 or S'Length > 2 or
        (S'Length > 1 and then S (S'First) = '0')
      then
         raise Constraint_Error;
      end if;
      for C of S loop
         if C not in '0' .. '9' then raise Constraint_Error; end if;
         N := N * 10 + Character'Pos (C) - Character'Pos ('0');
      end loop;
      return N;
   end Decimal;
   function Parse_Shape (S : String) return Shape is
   begin
      if S = "3" then return S3;
      elsif S = "5" then return S5;
      elsif S = "8" then return S8;
      else raise Constraint_Error;
      end if;
   end Parse_Shape;
   function Parse_Kind (S : String) return Encoding is
   begin
      if S = "2" then return GF4_Symbol;
      elsif S = "4" then return Pauli_Label;
      else raise Constraint_Error;
      end if;
   end Parse_Kind;
   function Nibble (C : Character) return Word is
   begin
      for I in Hex_Chars'Range loop
         if Hex_Chars (I) = C then return Word (I - 1); end if;
      end loop;
      raise Constraint_Error;
   end Nibble;
   function Parse_Words (S : String; Count : Positive) return Words is
      R : Words (1 .. Count) := [others => 0];
      J : Positive := S'First;
   begin
      if S'Length /= 16 * Count then raise Constraint_Error; end if;
      for I in R'Range loop
         for B in 0 .. 7 loop
            R (I) := R (I) or
              ((16 * Nibble (S (J)) + Nibble (S (J + 1))) * 2 ** (8 * B));
            J := J + 2;
         end loop;
      end loop;
      return R;
   end Parse_Words;
   procedure Show (A : Words) is
      V : Natural;
   begin
      for W of A loop
         for B in 0 .. 7 loop
            V := Natural ((W / 2 ** (8 * B)) and 255);
            Put (Hex_Chars (1 + V / 16));
            Put (Hex_Chars (1 + V mod 16));
         end loop;
      end loop;
   end Show;
begin
   if Argument_Count /= 6 then raise Constraint_Error; end if;
   declare
      Mode : constant String := Argument (1);
      S : constant Shape := Parse_Shape (Argument (2));
      K : constant Encoding := Parse_Kind (Argument (3));
      P : constant Words := Parse_Words (Argument (5), Payload_Count (S, K));
      M : constant Words := Parse_Words (Argument (6), Mask_Count (S));
   begin
      if Mode = "transform" then
         declare
            T : constant Symmetry := Symmetry (Decimal (Argument (4)));
            RP : Words (1 .. Payload_Count (S, K)) := [others => 0];
            RM : Words (1 .. Mask_Count (S)) := [others => 0];
         begin
            Transform (S, K, T, P, M, RP, RM);
            Show (RP); Put (" "); Show (RM); New_Line;
         end;
      elsif Mode = "project" and S = S8 then
         declare
            Target : constant Shape := Parse_Shape (Argument (4));
            RP : Words (1 .. Payload_Count (Target, K)) := [others => 0];
            RM : Words (1 .. Mask_Count (Target)) := [others => 0];
         begin
            Project (Target, K, P, M, RP, RM);
            Show (RP); Put (" "); Show (RM); New_Line;
         end;
      else
         raise Constraint_Error;
      end if;
   end;
exception
   when others =>
      Put_Line (Standard_Error, "REFUSED: invalid lattice request or execution failure");
      Set_Exit_Status (Failure);
end Qec_Lattice_603_Cli;
