-- SPDX-License-Identifier: MPL-2.0
-- Generation IV syndrome-only native batch interface to frozen kernels.
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Text_IO; use Ada.Text_IO;
with QEC_GF3;
with QEC_Qutrit;
with QEC_Configurable;
with QEC_Toric;
procedure QEC_Decoder_CLI is
   package F renames QEC_GF3;
   package Q renames QEC_Qutrit;
   package C renames QEC_Configurable;
   package T renames QEC_Toric;
   use type C.Preparation_Status;
   use type T.Lookup_Status;
   Count : Natural := 0;
   Line : String (1 .. 129);
   Last : Natural;

   function Symbol (Ch : Character) return F.Trit is
   begin
      if Ch not in '0' .. '2' then
         raise Constraint_Error;
      end if;
      return F.Trit (Character'Pos (Ch) - Character'Pos ('0'));
   end Symbol;

   function Image (V : F.Trit) return Character is
     (Character'Val (Character'Pos ('0') + Integer (V)));

   function Size (S : String; Low, High : Positive) return Positive is
      N : Natural := 0;
   begin
      if S'Length /= 1 or else S (S'First) not in '0' .. '9' then
         raise Constraint_Error;
      end if;
      N := Character'Pos (S (S'First)) - Character'Pos ('0');
      if N not in Low .. High then
         raise Constraint_Error;
      end if;
      return N;
   end Size;

   procedure Read_Target (N : Positive) is
   begin
      if Count = 8192 then
         raise Constraint_Error;
      end if;
      Get_Line (Line, Last);
      if Last /= N then
         raise Constraint_Error;
      end if;
      for I in 1 .. N loop
         if Line (I) not in '0' .. '2' then
            raise Constraint_Error;
         end if;
      end loop;
      Count := Count + 1;
   end Read_Target;

   procedure Fixed is
   begin
      for R in Q.Check_Index loop
         Put ("ROW ");
         for I in Q.Site_Index loop
            Put (Image (Q.Check_X (R,I)));
         end loop;
         for I in Q.Site_Index loop
            Put (Image (Q.Check_Z (R,I)));
         end loop;
         New_Line;
      end loop;
      Put_Line ("MODEL READY");
      while not End_Of_File loop
         Read_Target (4);
         declare
            S : Q.Syndrome_Vector;
         begin
            for I in S'Range loop
               S (I) := Symbol (Line (I));
            end loop;
            declare
               R : constant Q.Lookup_Result := Q.Lookup (S);
            begin
               if R.Found then
                  Put ("FOUND ");
                  for V of R.Correction.X loop
                     Put (Image (V));
                  end loop;
                  for V of R.Correction.Z loop
                     Put (Image (V));
                  end loop;
                  New_Line;
               else
                  Put_Line ("NO_REPRESENTATIVE");
               end if;
            end;
         end;
      end loop;
   end Fixed;

   procedure Config is
      N : constant Positive := Size (Argument (2),1,5);
      M : constant Natural := Argument_Count - 2;
      D : C.Code_Definition;
   begin
      if M not in 1 .. 4 then
         raise Constraint_Error;
      end if;
      D.Sites := N;
      D.Rows := M;
      for R in 1 .. M loop
         declare
            Row : constant String := Argument (R+2);
         begin
            if Row'Length /= 2*N then
               raise Constraint_Error;
            end if;
            for I in 1 .. N loop
               D.X (R)(I) := Symbol (Row (I));
               D.Z (R)(I) := Symbol (Row (N+I));
            end loop;
         end;
         Put ("ROW ");
         for I in 1 .. N loop
            Put (Image (D.X (R)(I)));
         end loop;
         for I in 1 .. N loop
            Put (Image (D.Z (R)(I)));
         end loop;
         New_Line;
      end loop;
      declare
         Model : constant C.Prepared_Code := C.Prepare (D);
         Ready : constant Boolean := C.Status_Of (Model) = C.Ready;
      begin
         Put_Line (if Ready then "MODEL READY" else "MODEL CODE_REFUSED");
         while not End_Of_File loop
            Read_Target (M);
            if not Ready then
               Put_Line ("CODE_REFUSED");
            else
               declare
                  S : C.Syndrome_Vector := [others => 0];
               begin
                  for I in 1 .. M loop
                     S (I) := Symbol (Line (I));
                  end loop;
                  declare
                     R : constant C.Correction_Result := C.Lookup (Model,S);
                  begin
                     if R.Found then
                        Put ("FOUND ");
                        for I in 1 .. N loop
                           Put (Image (R.Correction.X (I)));
                        end loop;
                        for I in 1 .. N loop
                           Put (Image (R.Correction.Z (I)));
                        end loop;
                        New_Line;
                     else
                        Put_Line ("NO_REPRESENTATIVE");
                     end if;
                  end;
               end;
            end if;
         end loop;
      end;
   end Config;

   procedure Toric is
      LX : constant T.Period := Size (Argument (2),2,6);
      LY : constant T.Period := Size (Argument (3),2,6);
      Model : constant T.Prepared := T.Prepare (LX,LY);
      N : constant Positive := T.Sites (Model);
      HX : constant T.Matrix := T.Checks (Model,True);
      HZ : constant T.Matrix := T.Checks (Model,False);
   begin
      for R in HX'Range (1) loop
         Put ("ROW ");
         for I in 1 .. N loop
            Put (Image (HX (R,I)));
         end loop;
         Put_Line (String'(1 .. N => '0'));
      end loop;
      for R in HZ'Range (1) loop
         Put ("ROW ");
         Put (String'(1 .. N => '0'));
         for I in 1 .. N loop
            Put (Image (HZ (R,I)));
         end loop;
         New_Line;
      end loop;
      Put_Line ("MODEL READY");
      while not End_Of_File loop
         Read_Target (N);
         declare
            S : T.Vector (1 .. N);
         begin
            for I in 1 .. N loop
               S (I) := Symbol (Line (I));
            end loop;
            declare
               R : constant T.Correction := T.Lookup (Model,S);
            begin
               if R.Status = T.Found then
                  Put ("FOUND ");
                  for I in 1 .. N loop
                     Put (Image (if R.Site = I then R.X else 0));
                  end loop;
                  for I in 1 .. N loop
                     Put (Image (if R.Site = I then R.Z else 0));
                  end loop;
                  New_Line;
               else
                  Put_Line (T.Lookup_Status'Image (R.Status));
               end if;
            end;
         end;
      end loop;
   end Toric;
begin
   if Argument_Count = 1 and then Argument (1) = "fixed" then
      Fixed;
   elsif Argument_Count in 3 .. 6 and then Argument (1) = "config" then
      Config;
   elsif Argument_Count = 3 and then Argument (1) = "toric" then
      Toric;
   else
      raise Constraint_Error;
   end if;
exception
   when Constraint_Error | End_Error =>
      Put_Line (Standard_Error,"invalid syndrome-only decoder input");
      Set_Exit_Status (Failure);
end QEC_Decoder_CLI;
