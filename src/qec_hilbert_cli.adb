-- SPDX-License-Identifier: MPL-2.0
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Text_IO; use Ada.Text_IO;
with QEC_Hilbert; use QEC_Hilbert;
with QEC_Tomo;
procedure QEC_Hilbert_CLI is
   procedure Write_Route (R : Route) is
   begin
      Put (Outcome'Image (R.Status) & Natural'Image (R.Cost) &
           Natural'Image (R.Explored) & Natural'Image (R.Length));
      for I in 1 .. R.Length loop
         Put (Channel'Image (R.Nodes (I)));
      end loop;
      New_Line;
   end Write_Route;

   procedure Clocks is
   begin
      for L in P.Level loop
         Put_Line (P.Level'Image (L) & Positive'Image (P.Carrier (L)));
         for I in 0 .. P.Carrier (L) - 1 loop
            Put_Line (Channel'Image (I) & P.Tag'Image (P.Shift (I)) &
              Channel'Image (P.Back (P.Shift (I))) & Mask'Image (Singleton (I)) &
              Integer'Image (Back_Mask (Singleton (I))));
         end loop;
      end loop;
      for I in Channel loop
         for L in P.Level loop
            Put (Channel'Image (Prefix (I, L)));
         end loop;
         New_Line;
      end loop;
      Put_Line (Integer'Image (Back_Mask (0)) & " " & Integer'Image (Back_Mask (3)));
   end Clocks;

   procedure Run is
      N : Network;
      Pending : Route;
      S, T, A, B : Channel := 0;
      M : Algorithm;
      ID : Payload_ID;
      Data : Payload;
      R : Route;
      Admit : Admission;
      Released : Boolean;
      Buffer : String (1 .. 1025);
      Last, Pos, Count : Natural := 0;
      function Token return String is
         First : Natural;
      begin
         while Pos <= Last and then Buffer (Pos) = ' ' loop
            Pos := Pos + 1;
         end loop;
         First := Pos;
         while Pos <= Last and then Buffer (Pos) /= ' ' loop
            Pos := Pos + 1;
         end loop;
         if First = Pos then
            raise Constraint_Error with "missing token";
         end if;
         return Buffer (First .. Pos - 1);
      end Token;
      function Number return Natural is
         V : constant String := Token;
      begin
         if V'Length > 7 then
            raise Constraint_Error;
         end if;
         for C of V loop
            if C not in '0' .. '9' then
               raise Constraint_Error;
            end if;
         end loop;
         return Natural'Value (V);
      end Number;
      procedure Finish is
      begin
         while Pos <= Last and then Buffer (Pos) = ' ' loop
            Pos := Pos + 1;
         end loop;
         if Pos <= Last then
            raise Constraint_Error with "extra input";
         end if;
      end Finish;
      function Read_Mask return Mask is
         V : constant String := Token;
         Bits : Mask := 0;
      begin
         if V'Length /= 64 then
            raise Constraint_Error;
         end if;
         for I in Channel loop
            case V (V'First + I) is
               when '1' => Bits := Bits or Singleton (I);
               when '0' => null;
               when others => raise Constraint_Error;
            end case;
         end loop;
         return Bits;
      end Read_Mask;
   begin
      while not End_Of_File loop
         if Count = 20_000 then
            raise Constraint_Error;
         end if;
         Get_Line (Buffer, Last);
         if Last = Buffer'Last then
            raise Constraint_Error;
         end if;
         Pos := 1;
         Count := Count + 1;
         declare
            Cmd : constant String := Token;
         begin
            if Cmd = "C" then
               declare
                  Axes : constant Axis_Mask := Number;
                  Limit : constant P.Capacity := Number;
                  Bits : constant Mask := Read_Mask;
               begin
                  Finish;
                  Configure (N, Axes, Bits, Limit);
                  Pending := (others => <>);
                  Put_Line ("OK");
               end;
            elsif Cmd = "G" then
               A := Number;
               B := Number;
               declare
                  Open : constant Natural := Number;
               begin
                  if Open > 1 then
                     raise Constraint_Error;
                  end if;
                  Finish;
                  Set_Guard (N, A, B, Open = 1);
                  Put_Line ("OK");
               end;
            elsif Cmd = "R" or Cmd = "D" then
               M := Algorithm'Val (Number);
               A := Number;
               B := Number;
               Finish;
               R := Find (N, A, B, M);
               if Cmd = "D" then
                  S := A;
                  T := B;
                  Pending := R;
               end if;
               Write_Route (R);
            elsif Cmd = "T" then
               -- Explicit untrusted path proposal for admission controls.
               A := Number;
               B := Number;
               R := (Status => Found, others => <>);
               R.Length := Number;
               R.Cost := Number;
               for I in 1 .. R.Length loop
                  R.Nodes (I) := Number;
               end loop;
               Finish;
               S := A;
               T := B;
               Pending := R;
               Put_Line ("OK");
            elsif Cmd = "A" then
               ID := Number;
               Data := Token;
               Finish;
               Reserve (N, S, T, Pending, ID, Data, Admit);
               Put_Line (Admission'Image (Admit));
            elsif Cmd = "F" then
               ID := Number;
               Finish;
               Release (N, ID, Released, Data);
               if Released then
                  Put_Line ("RELEASED " & Data);
               else
                  Put_Line ("UNKNOWN");
               end if;
            elsif Cmd = "S" then
               Finish;
               declare
                  C : constant Coverage := Inspect (N);
               begin
                  Put_Line (Natural'Image (C.Missing) & Natural'Image (C.Guarded) &
                    Natural'Image (C.Saturated) & Natural'Image (C.Available) &
                    Natural'Image (C.Used) & Natural'Image (C.Active) &
                    Natural'Image (C.Last_ID) & Natural'Image (C.Leakage) &
                    Natural'Image (C.Debt));
               end;
            elsif Cmd = "U" then
               Finish;
               for I in Channel loop
                  for J in Channel loop
                     Put (Character'Val (Character'Pos ('0') + Usage (N, I, J)));
                  end loop;
               end loop;
               New_Line;
            elsif Cmd = "O" then
               Data := Token;
               Finish;
               declare
                  X : QEC_Tomo.Vector;
               begin
                  for I in Channel loop
                     if Data (I + 1) not in '0' .. '2' then
                        raise Constraint_Error;
                     end if;
                     X (I) := Character'Pos (Data (I + 1)) - Character'Pos ('0');
                  end loop;
                  Put_Line (QEC_Tomo.Key'Image (QEC_Tomo.Signature (X, QEC_Tomo.Combined)) &
                    QEC_Tomo.Key'Image (QEC_Tomo.Signature (X, QEC_Tomo.Quadratic)));
               end;
            else
               raise Constraint_Error with "unknown command";
            end if;
         end;
      end loop;
   end Run;
begin
   if Argument_Count /= 1 then
      raise Constraint_Error;
   end if;
   if Argument (1) = "clocks" then
      Clocks;
   elsif Argument (1) = "session" then
      Run;
   else
      raise Constraint_Error;
   end if;
exception
   when Constraint_Error =>
      Put_Line (Standard_Error, "invalid Hilbert network input");
      Set_Exit_Status (Failure);
end QEC_Hilbert_CLI;
