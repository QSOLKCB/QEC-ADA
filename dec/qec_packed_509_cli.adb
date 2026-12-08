-- SPDX-License-Identifier: MPL-2.0
-- Offline batch evaluator and GF(4) arithmetic benchmark, not a decoder API.
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Directories;
with Ada.Real_Time; use Ada.Real_Time;
with Ada.Streams; use Ada.Streams;
with Ada.Streams.Stream_IO;
with Ada.Text_IO; use Ada.Text_IO;
with Ada.Strings; use Ada.Strings;
with Ada.Strings.Fixed; use Ada.Strings.Fixed;
with Qec_Ququart_Oracle; use Qec_Ququart_Oracle;
with Qec_Four_State;
procedure Qec_Packed_509_Cli is
   package IO renames Ada.Streams.Stream_IO;
   package F renames Qec_Four_State;
   use type F.Word;
   use type IO.Count;
   Max_Records : constant := 2_097_169;
   type Bytes is access Stream_Element_Array;
   type Lane_Syndromes is array (Natural range 0 .. 1023) of Syndrome;
   type Lane_Spans is array (Natural range 0 .. 1023) of Boolean;
   type Corrections is array (Syndrome) of F.Word;
   LS : Lane_Syndromes;
   SS : Lane_Spans;
   CR : Corrections;
   Input, Output : Bytes;
   File : IO.File_Type;
   Start, Prepared, Computed, Written : Time;
   Count, In_Width, Out_Width : Natural;
   Last, I, J : Stream_Element_Offset;
   Is_Word, Fast : Boolean;
   E, Residual : Pattern;
   A, B, Sum, Product, Result, C : F.Word;
   S : Syndrome;
   D : Decision;
   function Ns (T : Time_Span) return String is
     (Trim (Long_Long_Integer'Image
       (Long_Long_Integer (Long_Long_Float (To_Duration (T)) * 1.0E9)), Both));
   function Read_LE (At_Byte : Stream_Element_Offset; Width : Positive) return F.Word is
      V : F.Word := 0;
   begin
      for K in reverse 0 .. Width - 1 loop
         V := V * 256 + F.Word (Input (At_Byte + Stream_Element_Offset (K)));
      end loop;
      return V;
   end Read_LE;
   procedure Write_LE (At_Byte : Stream_Element_Offset; Width : Positive; Value : F.Word) is
      V : F.Word := Value;
   begin
      for K in 0 .. Width - 1 loop
         Output (At_Byte + Stream_Element_Offset (K)) := Stream_Element (V and 255);
         V := V / 256;
      end loop;
   end Write_LE;
begin
   Start := Clock;
   if Argument_Count /= 4 then raise Constraint_Error; end if;
   if Argument (1) /= "syndrome" and then Argument (1) /= "word" then
      raise Constraint_Error;
   end if;
   if Argument (2) /= "scalar" and then Argument (2) /= "packed" then
      raise Constraint_Error;
   end if;
   Is_Word := Argument (1) = "word";
   Fast := Argument (2) = "packed";
   In_Width := (if Is_Word then 16 else 3);
   Out_Width := (if Is_Word then 16 else 5);
   if Ada.Directories.Exists (Argument (4)) or else
      Argument (3) = Argument (4)
   then raise Constraint_Error; end if;
   IO.Open (File, IO.In_File, Argument (3));
   declare
      Size : constant IO.Count := IO.Size (File);
   begin
      if Size mod IO.Count (In_Width) /= 0 or else
         Size > IO.Count (Max_Records * In_Width)
      then raise Constraint_Error; end if;
      Count := Natural (Size / IO.Count (In_Width));
   end;
   Input := new Stream_Element_Array (1 .. Stream_Element_Offset (Count * In_Width));
   Output := new Stream_Element_Array (1 .. Stream_Element_Offset (Count * Out_Width));
   if Count > 0 then
      IO.Read (File, Input.all, Last);
      if Last /= Input'Last then raise Constraint_Error; end if;
   end if;
   if not IO.End_Of_File (File) then raise Constraint_Error; end if;
   IO.Close (File);
   -- Admit the entire request before creating any output.
   if not Is_Word then
      for K in 0 .. Count - 1 loop
         if Input (Stream_Element_Offset (3 * K + 3)) > 15 then
            raise Constraint_Error;
         end if;
      end loop;
      if Fast then
         for L in LS'Range loop
            LS (L) := Measure (Pattern (L));
            SS (L) := Is_Stabilizer (Pattern (L));
         end loop;
         for Key in Syndrome loop
            D := Decode (Key);
            CR (Key) := F.Word (Key) or
              (if D.Found then 256 * F.Word (D.Correction)
               else 16#1_FFFF_FF00#);
         end loop;
      end if;
   end if;
   Prepared := Clock;
   for K in 0 .. Count - 1 loop
      I := Stream_Element_Offset (K * In_Width + 1);
      J := Stream_Element_Offset (K * Out_Width + 1);
      if Is_Word then
         A := Read_LE (I, 8);
         B := Read_LE (I + 8, 8);
         if Fast then
            Sum := F.Packed_Add (A, B);
            Product := F.Packed_Mul (A, B);
         else
            Sum := 0; Product := 0;
            for L in F.Lane loop
               Sum := F.Put (Sum, L, F.Add (F.Get (A, L), F.Get (B, L)));
               Product := F.Put (Product, L, F.Mul (F.Get (A, L), F.Get (B, L)));
            end loop;
         end if;
         Write_LE (J, 8, Sum);
         Write_LE (J + 8, 8, Product);
      else
         E := Pattern (Read_LE (I, 3));
         if Fast then
            S := LS (Natural (E and 1023)) or 16 * LS (Natural (E / 1024));
            Result := CR (S);
            if Result / 2 ** 32 = 0 then
               Residual := E xor Pattern ((Result / 256) and 16#FFFFF#);
               if not (SS (Natural (Residual and 1023)) and
                       SS (Natural (Residual / 1024)))
               then Result := Result or 2 ** 33; end if;
            end if;
         else
            S := Measure (E); D := Decode (S);
            if D.Found then
               C := F.Word (D.Correction);
               Result := F.Word (S) or 256 * C or
                 (if Is_Stabilizer (E xor D.Correction) then 0 else 2 ** 33);
            else
               Result := F.Word (S) or 16#1_FFFF_FF00#;
            end if;
         end if;
         Write_LE (J, 5, Result);
      end if;
   end loop;
   Computed := Clock;
   IO.Create (File, IO.Out_File, Argument (4));
   if Count > 0 then IO.Write (File, Output.all); end if;
   IO.Close (File);
   Written := Clock;
   Put_Line (Ns (Prepared - Start) & " " & Ns (Computed - Prepared) &
             " " & Ns (Written - Computed));
exception
   when others =>
      if IO.Is_Open (File) then IO.Close (File); end if;
      Put_Line (Standard_Error, "REFUSED: invalid batch or execution failure");
      Set_Exit_Status (Failure);
end Qec_Packed_509_Cli;
