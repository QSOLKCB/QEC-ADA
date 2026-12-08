-- SPDX-License-Identifier: MPL-2.0
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Text_IO; use Ada.Text_IO;
with Ada.Strings; use Ada.Strings;
with Ada.Strings.Fixed; use Ada.Strings.Fixed;
with Ada.Streams; use Ada.Streams;
with Ada.Streams.Stream_IO;
with Qec_Ququart_Oracle; use Qec_Ququart_Oracle;
procedure Qec_Ququart_Oracle_Cli is
   package IO renames Ada.Streams.Stream_IO;
   function Decimal (S : String; Max : Natural) return Natural is
      N : Natural := 0;
      D : Natural;
   begin
      if S'Length = 0 or else S'Length > 7 or else
        (S'Length > 1 and then S (S'First) = '0')
      then
         raise Constraint_Error;
      end if;
      for C of S loop
         if C not in '0' .. '9' then raise Constraint_Error; end if;
         D := Character'Pos (C) - Character'Pos ('0');
         N := 10 * N + D;
         if N > Max then raise Constraint_Error; end if;
      end loop;
      return N;
   end Decimal;
   function Image (N : Integer) return String is (Trim (Integer'Image (N), Both));
   procedure Show (S : Syndrome) is
      D : constant Decision := Decode (S);
   begin
      Put_Line (Image (Integer (S)) & " " &
        (if D.Found then Image (Integer (D.Correction)) else "-1"));
   end Show;
   procedure Census (Path : String) is
      File : IO.File_Type;
      Buffer : Stream_Element_Array (1 .. 5 * 1024);
      I : Stream_Element_Offset := 1;
      S : Syndrome;
      D : Decision;
      C : Natural;
      Outcome : Stream_Element;
   begin
      IO.Create (File, IO.Out_File, Path);
      for E in Pattern loop
         S := Measure (E);
         D := Decode (S);
         if D.Found then
            C := Natural (D.Correction);
            Outcome := (if Is_Stabilizer (E xor D.Correction) then 0 else 2);
         else
            C := 16#FFFFFF#;
            Outcome := 1;
         end if;
         Buffer (I) := Stream_Element (S);
         Buffer (I + 1) := Stream_Element (C mod 256);
         Buffer (I + 2) := Stream_Element ((C / 256) mod 256);
         Buffer (I + 3) := Stream_Element (C / 65536);
         Buffer (I + 4) := Outcome;
         I := I + 5;
         if I > Buffer'Last then
            IO.Write (File, Buffer);
            I := 1;
         end if;
      end loop;
      IO.Close (File);
   exception
      when others =>
         if IO.Is_Open (File) then IO.Close (File); end if;
         raise;
   end Census;
begin
   if Argument_Count = 1 and then Argument (1) = "table" then
      for S in Syndrome loop Show (S); end loop;
   elsif Argument_Count = 3 and then Argument (1) = "decode" and then
     Argument (2) = "packed-ququart.v1"
   then
      Show (Syndrome (Decimal (Argument (3), 255)));
   elsif Argument_Count = 2 and then Argument (1) = "census" then
      Census (Argument (2));
   else
      raise Constraint_Error;
   end if;
exception
   when others =>
      Put_Line (Standard_Error, "REFUSED: invalid request or execution failure");
      Set_Exit_Status (Failure);
end Qec_Ququart_Oracle_Cli;
