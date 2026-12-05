-- SPDX-License-Identifier: MPL-2.0
-- Bounded in-process benchmark. Linux RSS is read after native execution.
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Exceptions; use Ada.Exceptions;
with Ada.Real_Time; use Ada.Real_Time;
with Ada.Strings; use Ada.Strings;
with Ada.Strings.Fixed; use Ada.Strings.Fixed;
with Ada.Text_IO; use Ada.Text_IO;
with QEC_Toric; use QEC_Toric;
procedure QEC_Perf is
   Max_Batch : constant := 1024;
   type Mode is (Scalar, Cached, OPT);

   function Read_Number (S : String; Limit : Positive) return Positive is
      V : Natural;
   begin
      if S'Length not in 1 .. 4 then
         raise Constraint_Error with "invalid number";
      end if;
      for C of S loop
         if C not in '0' .. '9' then
            raise Constraint_Error with "invalid number";
         end if;
      end loop;
      V := Natural'Value (S);
      if V not in 1 .. Limit then
         raise Constraint_Error with "number outside bounds";
      end if;
      return V;
   end Read_Number;

   function Read_Mode (S : String) return Mode is
   begin
      if S = "scalar" then return Scalar;
      elsif S = "cached" then return Cached;
      elsif S = "opt" then return OPT;
      else raise Constraint_Error with "unknown benchmark mode";
      end if;
   end Read_Mode;

   function Read_Trit (C : Character) return Trit is
   begin
      if C not in '0' .. '2' then
         raise Constraint_Error with "invalid input trit";
      end if;
      return Trit (Character'Pos (C) - Character'Pos ('0'));
   end Read_Trit;

   function Image (V : Vector) return String is
      S : String (1 .. V'Length);
   begin
      for J in S'Range loop
         S (J) := Character'Val (Character'Pos ('0') + Integer (V (J)));
      end loop;
      return S;
   end Image;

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

   procedure Run is
      Path : constant Mode := Read_Mode (Argument (1));
      LX : constant Period := Read_Number (Argument (2), Max_Period);
      LY : constant Period := Read_Number (Argument (3), Max_Period);
      Count : constant Positive := Read_Number (Argument (4), Max_Batch);
      N : constant Positive := 2 * LX * LY;
      subtype Row_Vector is Vector (1 .. N);
      type Batch is array (Positive range <>) of Row_Vector;
      Xs, Zs, Results : Batch (1 .. Count);
      Buffer : String (1 .. 2 * Max_Sites + 1);
      Last : Natural;
      Started, Prepared_At, Finished : Time;
      RSS : Natural;
   begin
      -- Read exactly the declared bounded batch before measuring.
      for I in 1 .. Count loop
         Get_Line (Buffer, Last);
         if Last /= 2 * N then
            raise Constraint_Error with "wrong workload line width";
         end if;
         for J in 1 .. N loop
            Xs (I) (J) := Read_Trit (Buffer (J));
            Zs (I) (J) := Read_Trit (Buffer (N + J));
         end loop;
      end loop;
      if not End_Of_File then
         raise Constraint_Error with "extra workload input";
      end if;
      Started := Clock;
      declare
         M : constant Prepared := Prepare (LX, LY);
      begin
         Prepared_At := Clock;
         -- Same batch, preparation and result stores in all three paths.
         -- Full outputs escape the timed loop, not just a checksum.
         for I in 1 .. Count loop
            case Path is
               when Scalar => Results (I) := Scalar_Syndrome (M, Xs (I), Zs (I));
               when Cached => Results (I) := Cached_Syndrome (M, Xs (I), Zs (I));
               when OPT => Results (I) := OPT_Syndrome (M, Xs (I), Zs (I));
            end case;
         end loop;
         Finished := Clock;
         RSS := Native_Peak_RSS_KiB;
      end;
      Field ("prepare_ns", Ns (Prepared_At - Started));
      Field ("kernel_ns", Ns (Finished - Prepared_At));
      Field ("rss_kib", Long_Long_Integer (RSS));
      Field ("count", Long_Long_Integer (Count));
      for V of Results loop
         Put_Line (Image (V));
      end loop;
   end Run;
begin
   if Argument_Count /= 4 then
      raise Constraint_Error with "usage: scalar|cached|opt LX LY count";
   end if;
   Run;
exception
   when E : Constraint_Error | End_Error | Use_Error | Name_Error =>
      Put_Line (Standard_Error, "invalid benchmark: " & Exception_Message (E));
      Set_Exit_Status (Failure);
end QEC_Perf;
