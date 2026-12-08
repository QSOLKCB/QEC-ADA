-- SPDX-License-Identifier: MPL-2.0
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Text_IO; use Ada.Text_IO;
with Ada.Strings; use Ada.Strings;
with Ada.Strings.Fixed; use Ada.Strings.Fixed;
with Qec_Ququart_Oracle; use Qec_Ququart_Oracle;
with Qec_Information_506; use Qec_Information_506;
procedure Qec_Information_506_Cli is
   function N (I : Positive; Max : Natural) return Natural is
      S : constant String := Argument (I);
      R : Natural := 0;
   begin
      if S'Length = 0 or else S'Length > 3 or else
         (S'Length > 1 and then S (S'First) = '0')
      then raise Constraint_Error; end if;
      for C of S loop
         if C not in '0' .. '9' then raise Constraint_Error; end if;
         R := R * 10 + Character'Pos (C) - Character'Pos ('0');
      end loop;
      if R > Max then raise Constraint_Error; end if;
      return R;
   end N;
   function Img (I : Integer) return String is (Trim (Integer'Image (I), Both));
   procedure Emit (R : Summary) is
   begin
      Put_Line (Img (R.States) & " " & Img (R.Cosets) & " " &
                Img (R.Representative) & " " & Img (R.Status));
   end Emit;
   type Masks is array (Positive range <>) of Syndrome;
   Fixed : constant Masks := [0, 15, 85, 170, 240, 255];
begin
   if Argument_Count = 1 and then Argument (1) = "audit" then
      for D in Domain loop
         for M of Fixed loop
            for V in Syndrome loop
               if (V and not M) = 0 then
                  Put (Img (Domain'Pos (D)) & " " & Img (Natural (M)) & " " & Img (Natural (V)) & " ");
                  Emit (Inspect (D, M, V));
               end if;
            end loop;
         end loop;
      end loop;
   elsif Argument_Count = 4 and then Argument (1) = "query" then
      Emit (Inspect (Domain'Val (N (2, 4)), Syndrome (N (3, 255)), Syndrome (N (4, 255))));
   elsif Argument_Count = 6 and then Argument (1) = "intersect" then
      Emit (Intersect (Domain'Val (N (2, 4)), Syndrome (N (3, 255)), Syndrome (N (4, 255)),
                       Syndrome (N (5, 255)), Syndrome (N (6, 255))));
   else
      raise Constraint_Error;
   end if;
exception
   when others =>
      Put_Line (Standard_Error, "REFUSED: invalid observation request");
      Set_Exit_Status (Failure);
end Qec_Information_506_Cli;
