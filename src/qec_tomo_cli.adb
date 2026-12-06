-- SPDX-License-Identifier: MPL-2.0
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Text_IO; use Ada.Text_IO;
with QEC_Tomo; use QEC_Tomo;
procedure QEC_Tomo_CLI is
   procedure Emit (F : Fault_List) is
   begin
      for M in Method loop
         Put (Key'Image (Sparse (F, M)));
      end loop;
      New_Line;
   end Emit;

   procedure Catalog is
   begin
      Emit (Fault_List'(1 .. 0 => (0, 0)));
      for I in Channel loop
         for D in 1 .. 2 loop
            Emit ((1 => (I, D)));
         end loop;
      end loop;
      for I in Channel loop
         for J in I + 1 .. Channel'Last loop
            for D in 1 .. 2 loop
               for E in 1 .. 2 loop
                  Emit (((I, D), (J, E)));
               end loop;
            end loop;
         end loop;
      end loop;
      for I in Channel loop
         for J in I + 1 .. Channel'Last loop
            for K in J + 1 .. Channel'Last loop
               for D in 1 .. 2 loop
                  for E in 1 .. 2 loop
                     for F in 1 .. 2 loop
                        Emit (((I, D), (J, E), (K, F)));
                     end loop;
                  end loop;
               end loop;
            end loop;
         end loop;
      end loop;
   end Catalog;

   procedure Batch (M : Method) is
      Buffer : String (1 .. 65);
      Last, Count : Natural := 0;
      X : Vector;
   begin
      while not End_Of_File loop
         if Count = 20_000 then
            raise Constraint_Error;
         end if;
         Get_Line (Buffer, Last);
         if Last /= 64 then
            raise Constraint_Error;
         end if;
         for I in Channel loop
            if Buffer (I + 1) not in '0' .. '2' then
               raise Constraint_Error;
            end if;
            X (I) := Character'Pos (Buffer (I + 1)) - Character'Pos ('0');
         end loop;
         Put_Line (Key'Image (Signature (X, M)));
         Count := Count + 1;
      end loop;
   end Batch;

   procedure Run is
      Arg : constant String := Argument (1);
   begin
      if Arg = "field" then
         for A in Field_Element loop
            for B in Field_Element loop
               Put_Line (Field_Element'Image (Field_Multiply (A, B)));
            end loop;
         end loop;
      elsif Arg = "catalog" then
         Catalog;
      else
         Batch (Method'Value (Arg));
      end if;
   end Run;
begin
   if Argument_Count /= 1 then
      raise Constraint_Error;
   end if;
   Run;
exception
   when Constraint_Error =>
      Put_Line (Standard_Error, "invalid tomography mode or input");
      Set_Exit_Status (Failure);
end QEC_Tomo_CLI;
