-- SPDX-License-Identifier: MPL-2.0
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Exceptions; use Ada.Exceptions;
with Ada.Real_Time; use Ada.Real_Time;
with Ada.Strings; use Ada.Strings;
with Ada.Strings.Fixed; use Ada.Strings.Fixed;
with Ada.Text_IO; use Ada.Text_IO;
with QEC_Codec; use QEC_Codec;
with QEC_Dixon_OPT;
with QEC_Temporal;
with QEC_Codec_Primitives;
procedure QEC_Codec_CLI is
   use type D.Element;
   use type T.Vector;
   package P renames QEC_Codec_Primitives;
   Max_Batch : constant := 2048;
   Hex_Digits : constant String := "0123456789abcdef";
   function Ns (Span : Time_Span) return Long_Long_Integer is
     (Long_Long_Integer (Long_Long_Float (To_Duration (Span)) * 1.0E9));

   procedure Field (Name : String; Value : Long_Long_Integer) is
   begin
      Put_Line (Name & "=" & Trim (Long_Long_Integer'Image (Value), Both));
   end Field;

   function Native_Peak_RSS_KiB return Natural is
      Status_File : File_Type;
      Header : constant String := "VmHWM:";
   begin
      Open (Status_File, In_File, "/proc/self/status");
      while not End_Of_File (Status_File) loop
         declare
            Line : constant String := Get_Line (Status_File);
         begin
            if Line'Length > Header'Length
              and then Line (Line'First ..
                Line'First + Header'Length - 1) = Header
            then
               declare
                  First_Digit : Natural := 0;
                  Last_Digit : Natural := 0;
               begin
                  --  procfs normally separates the label and digits with
                  --  tabs, which Ada.Strings.Fixed.Trim does not strip.
                  for I in Line'First + Header'Length .. Line'Last loop
                     if Line (I) in '0' .. '9' then
                        if First_Digit = 0 then
                           First_Digit := I;
                        end if;
                        Last_Digit := I;
                     elsif First_Digit /= 0 then
                        exit;
                     elsif Line (I) /= ' '
                       and then Line (I) /= Character'Val (9)
                     then
                        raise Constraint_Error with "invalid VmHWM prefix";
                     end if;
                  end loop;
                  if First_Digit = 0 or else Last_Digit = Line'Last
                    or else Ada.Strings.Fixed.Trim
                      (Line (Last_Digit + 1 .. Line'Last),
                       Ada.Strings.Both) /= "kB"
                  then
                     raise Constraint_Error with
                       "unexpected /proc/self/status VmHWM unit";
                  end if;
                  declare
                     Peak : constant Natural := Natural'Value
                       (Line (First_Digit .. Last_Digit));
                  begin
                     if Peak = 0 then
                        raise Constraint_Error with "zero VmHWM";
                     end if;
                     Close (Status_File);
                     return Peak;
                  end;
               end;
            end if;
         end;
      end loop;
      Close (Status_File);
      raise Constraint_Error with
        "native VmHWM unavailable; refusing inherited child rusage";
   end Native_Peak_RSS_KiB;


   function Hex (S : String) return String is
      R : String (1 .. S'Length * 2);
      Pos : Positive := 1;
   begin
      for C of S loop
         R (Pos) := Hex_Digits (Character'Pos (C) / 16 + 1);
         R (Pos + 1) := Hex_Digits (Character'Pos (C) mod 16 + 1);
         Pos := Pos + 2;
      end loop;
      return R;
   end Hex;

   function Unhex (S : String) return String is
      R : String (1 .. S'Length / 2);
      function Digit (C : Character) return Natural is
      begin
         for I in Hex_Digits'Range loop
            if C = Hex_Digits (I) then
               return I - 1;
            end if;
         end loop;
         raise Constraint_Error with "noncanonical hexadecimal";
      end Digit;
   begin
      if S'Length mod 2 /= 0 then
         raise Constraint_Error;
      end if;
      for I in R'Range loop
         R (I) := Character'Val (16 * Digit (S (S'First + 2 * I - 2)) +
                                 Digit (S (S'First + 2 * I - 1)));
      end loop;
      return R;
   end Unhex;

   function Read_Element (S : String) return D.Element is
      X : D.Element;
   begin
      if S'Length /= 448 then
         raise Constraint_Error with "expected 64 seven-digit biased values";
      end if;
      for C of S loop
         if C not in '0' .. '9' then
            raise Constraint_Error;
         end if;
      end loop;
      for I in D.Channel loop
         X (I) := P.Unbias (P.Encoded'Value
           (S (S'First + 7 * I .. S'First + 7 * I + 6)));
      end loop;
      return X;
   end Read_Element;

   function Image (X : D.Element) return String is
      R : String (1 .. 448);
      V : Natural;
   begin
      for I in D.Channel loop
         V := P.Bias (X (I));
         for J in reverse 1 .. 7 loop
            R (7 * I + J) := Character'Val (Character'Pos ('0') + V mod 10);
            V := V / 10;
         end loop;
      end loop;
      return R;
   end Image;

   function Read_Trits (S : String) return T.Vector is
      X : T.Vector;
   begin
      if S'Length /= 64 then
         raise Constraint_Error;
      end if;
      for I in T.Channel loop
         if S (S'First + I) not in '0' .. '2' then
            raise Constraint_Error;
         end if;
         X (I) := Character'Pos (S (S'First + I)) - Character'Pos ('0');
      end loop;
      return X;
   end Read_Trits;

   function Trit_Image (X : T.Vector) return String is
      S : String (1 .. 64);
   begin
      for I in T.Channel loop
         S (I + 1) := Character'Val (Character'Pos ('0') + X (I));
      end loop;
      return S;
   end Trit_Image;

   function Count return Positive is
      S : constant String := Argument (2);
   begin
      if S'Length not in 1 .. 4 then
         raise Constraint_Error;
      end if;
      for C of S loop
         if C not in '0' .. '9' then
            raise Constraint_Error;
         end if;
      end loop;
      if Positive'Value (S) > Max_Batch then
         raise Constraint_Error;
      end if;
      return Positive'Value (S);
   end Count;

   procedure Codec_Batch (M : Method; N : Positive) is
      type Elements is array (Positive range <>) of D.Element;
      type Wire_Record is record
         Len : Natural range 0 .. 260 := 0;
         Data : String (1 .. 260) := [others => Character'Val (0)];
      end record;
      type Wires is array (Positive range <>) of Wire_Record;
      X, Y : Elements (1 .. N);
      W : Wires (1 .. N);
      Line : String (1 .. 449);
      Last : Natural;
      Start, Middle, Finish : Time;
      RSS : Natural;
   begin
      for I in X'Range loop
         Get_Line (Line, Last);
         X (I) := Read_Element (Line (1 .. Last));
      end loop;
      if not End_Of_File then
         raise Constraint_Error;
      end if;
      Start := Clock;
      for I in X'Range loop
         declare
            S : constant String := Encode (X (I), M);
         begin
            W (I).Len := S'Length;
            W (I).Data (1 .. S'Length) := S;
         end;
      end loop;
      Middle := Clock;
      for I in X'Range loop
         Y (I) := Decode (W (I).Data (1 .. W (I).Len), M);
      end loop;
      Finish := Clock;
      for I in X'Range loop
         if X (I) /= Y (I) then
            raise Program_Error with "codec roundtrip";
         end if;
      end loop;
      RSS := Native_Peak_RSS_KiB;
      Field ("prepare_ns", 0);
      Field ("encode_ns", Ns (Middle - Start));
      Field ("decode_ns", Ns (Finish - Middle));
      Field ("rss_kib", Long_Long_Integer (RSS));
      Field ("element_bits", Long_Long_Integer (D.Element'Size));
      Field ("element_alignment", Long_Long_Integer (D.Element'Alignment));
      Field ("wire_record_bits", Long_Long_Integer (Wire_Record'Size));
      Field ("wire_record_alignment", Long_Long_Integer (Wire_Record'Alignment));
      Field ("element_stride_bits", Long_Long_Integer (Elements'Component_Size));
      Field ("wire_stride_bits", Long_Long_Integer (Wires'Component_Size));
      for I in X'Range loop
         Put_Line (Hex (W (I).Data (1 .. W (I).Len)) & " " & Image (Y (I)));
      end loop;
   end Codec_Batch;

   procedure Product_Batch (Optimized : Boolean; N : Positive) is
      type Elements is array (Positive range <>) of D.Element;
      X, Y, Z : Elements (1 .. N);
      Line : String (1 .. 897);
      Last : Natural;
      Start, Prepared, Finish : Time;
      Plan_Bits : Long_Long_Integer := 0;
   begin
      for I in X'Range loop
         Get_Line (Line, Last);
         if Last /= 896 then
            raise Constraint_Error;
         end if;
         X (I) := Read_Element (Line (1 .. 448));
         Y (I) := Read_Element (Line (449 .. 896));
      end loop;
      if not End_Of_File then
         raise Constraint_Error;
      end if;
      Start := Clock;
      if Optimized then
         declare
            Plan : constant QEC_Dixon_OPT.Plan := QEC_Dixon_OPT.Prepare;
         begin
            Prepared := Clock;
            Plan_Bits := Long_Long_Integer (Plan'Size);
            for I in X'Range loop
               Z (I) := QEC_Dixon_OPT.Multiply (Plan, X (I), Y (I));
            end loop;
            Finish := Clock;
         end;
      else
         Prepared := Start;
         for I in X'Range loop
            Z (I) := D.Multiply (X (I), Y (I));
         end loop;
         Finish := Clock;
      end if;
      Field ("prepare_ns", Ns (Prepared - Start));
      Field ("kernel_ns", Ns (Finish - Prepared));
      Field ("rss_kib", Long_Long_Integer (Native_Peak_RSS_KiB));
      Field ("plan_bits", Plan_Bits);
      for V of Z loop
         Put_Line (Image (V));
      end loop;
   end Product_Batch;

   procedure Decode_Batch (M : Method; N : Positive) is
      Line : String (1 .. 521);
      Last : Natural;
   begin
      for I in 1 .. N loop
         Get_Line (Line, Last);
         if Last > 520 then
            raise Constraint_Error;
         end if;
         Put_Line (Image (Decode (Unhex (Line (1 .. Last)), M)));
      end loop;
      if not End_Of_File then
         raise Constraint_Error;
      end if;
   end Decode_Batch;

   procedure Packed_Batch (N : Positive) is
      Line : String (1 .. 65);
      Last : Natural;
      X : T.Vector;
      K : T.Key;
   begin
      for I in 1 .. N loop
         Get_Line (Line, Last);
         X := Read_Trits (Line (1 .. Last));
         K := T.Signature (X, T.Quadratic);
         Put_Line (Hex (Pack_Trits (X)) & " " & Trit_Image (Unpack_Trits (Pack_Trits (X))) &
                   " " & Hex (Pack_Key (K)) & Natural'Image (Unpack_Key (Pack_Key (K))));
      end loop;
      if not End_Of_File then
         raise Constraint_Error;
      end if;
   end Packed_Batch;

   procedure Reconstruct_Batch (N : Positive) is
      Start : constant Time := Clock;
      Plan : constant QEC_Temporal.Plan := QEC_Temporal.Prepare;
      Prepared : constant Time := Clock;
      Line : String (1 .. 73);
      Last : Natural;
      X : T.Vector;
      O : QEC_Temporal.Observations;
      Valid : Boolean;
   begin
      Field ("prepare_ns", Ns (Prepared - Start));
      Field ("plan_bits", Long_Long_Integer (Plan'Size));
      for I in 1 .. N loop
         Get_Line (Line, Last);
         if Last /= 72 then
            raise Constraint_Error;
         end if;
         for F in QEC_Temporal.Frame loop
            O (F) := Unpack_Key (Unhex (Line (4 * F + 1 .. 4 * F + 4)));
         end loop;
         QEC_Temporal.Reconstruct (Plan, O, X, Valid);
         if Valid then
            Put_Line (Trit_Image (X));
         else
            Put_Line ("INCONSISTENT");
         end if;
      end loop;
      if not End_Of_File then
         raise Constraint_Error;
      end if;
   end Reconstruct_Batch;

   procedure Run is
      Mode : constant String := Argument (1);
      N : constant Positive := Count;
   begin
      if Mode = "scalar" or Mode = "opt" then
         Product_Batch (Mode = "opt", N);
      elsif Mode = "packed" then
         Packed_Batch (N);
      elsif Mode = "reconstruct" then
         Reconstruct_Batch (N);
      elsif Mode = "decode_trits" then
         declare
            Line : String (1 .. 27);
            Last : Natural;
         begin
            for I in 1 .. N loop
               Get_Line (Line, Last);
               if Last /= 26 then
                  raise Constraint_Error;
               end if;
               Put_Line (Trit_Image (Unpack_Trits (Unhex (Line (1 .. Last)))));
            end loop;
         end;
         if not End_Of_File then
            raise Constraint_Error;
         end if;
      elsif Mode = "decode_key" then
         declare
            Line : String (1 .. 5);
            Last : Natural;
         begin
            for I in 1 .. N loop
               Get_Line (Line, Last);
               if Last /= 4 then
                  raise Constraint_Error;
               end if;
               Put_Line (Natural'Image (Unpack_Key (Unhex (Line (1 .. Last)))));
            end loop;
         end;
         if not End_Of_File then
            raise Constraint_Error;
         end if;
      elsif Mode'Length > 7 and then Mode (Mode'First .. Mode'First + 6) = "decode_" then
         Decode_Batch (Method'Value (Mode (Mode'First + 7 .. Mode'Last)), N);
      else
         Codec_Batch (Method'Value (Mode), N);
      end if;
   end Run;
begin
   if Argument_Count /= 2 then
      raise Constraint_Error;
   end if;
   Run;
exception
   when E : Constraint_Error | End_Error | Use_Error | Name_Error =>
      Put_Line (Standard_Error, "invalid codec experiment: " & Exception_Message (E));
      Set_Exit_Status (Failure);
end QEC_Codec_CLI;
