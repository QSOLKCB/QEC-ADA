-- SPDX-License-Identifier: MPL-2.0
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Text_IO; use Ada.Text_IO;
with QEC_Dixon; use QEC_Dixon;
procedure QEC_Dixon_CLI is
   function Signed (B : Signed_Basis) return Integer is
     (if B.Negative then -Integer (B.Index + 1) else Integer (B.Index + 1));
   procedure Write_Vector (X : Element) is
   begin
      for V of X loop
         Put (Long_Long_Integer'Image (V) & " ");
      end loop;
      New_Line;
   end Write_Vector;
   function Read_Value (S : String; Pos : in out Natural) return Coefficient is
      First : Natural;
   begin
      while Pos <= S'Last and then S (Pos) = ' ' loop
         Pos := Pos + 1;
      end loop;
      First := Pos;
      if Pos <= S'Last and then S (Pos) = '-' then
         Pos := Pos + 1;
      end if;
      if Pos > S'Last or else S (Pos) not in '0' .. '9' then
         raise Constraint_Error;
      end if;
      while Pos <= S'Last and then S (Pos) in '0' .. '9' loop
         Pos := Pos + 1;
      end loop;
      if Pos - First > 8 or else
        (Pos <= S'Last and then S (Pos) /= ' ')
      then
         raise Constraint_Error;
      end if;
      return Coefficient'Value (S (First .. Pos - 1));
   end Read_Value;
   procedure Read_Vector (S : String; Pos : in out Natural; X : out Element) is
   begin
      for I in Channel loop
         X (I) := Read_Value (S, Pos);
      end loop;
   end Read_Vector;
   procedure Finish (S : String; Pos : in out Natural) is
   begin
      while Pos <= S'Last and then S (Pos) = ' ' loop
         Pos := Pos + 1;
      end loop;
      if Pos <= S'Last then
         raise Constraint_Error;
      end if;
   end Finish;
   procedure Static_Probe (Mode : String) is
   begin
      if Mode = "basis" then
         for I in Channel loop
            for J in Channel loop
               Put_Line (Integer'Image (Signed (Basis_Product (I, J))));
            end loop;
         end loop;
      elsif Mode = "assoc" then
         for I in Channel loop
            for J in Channel loop
               for K in Channel loop
                  declare
                     A : constant Signed_Basis := Basis_Product (I, J);
                     B : constant Signed_Basis := Basis_Product (J, K);
                     L : constant Signed_Basis := Basis_Product (A.Index, K);
                     R : constant Signed_Basis := Basis_Product (I, B.Index);
                  begin
                     Put_Line (Integer'Image ((if A.Negative then -1 else 1) * Signed (L))
                       & " " & Integer'Image ((if B.Negative then -1 else 1) * Signed (R)));
                  end;
               end loop;
            end loop;
         end loop;
      elsif Mode = "masks" then
         for I in Channel loop
            Put_Line (Channel'Image (P.Encode (I / 32, (I / 8) mod 4, I mod 8)) &
              " " & Mask'Image (Bit (I)) & " " & Mask'Image (Partner_Mask (Bit (I))) &
              " " & Natural'Image (Popcount (Bit (I))) &
              " " & Natural'Image (Popcount (not Bit (I))) &
              " " & Mask'Image (Support (Basis (I))));
         end loop;
      elsif Mode = "sectors" then
         for L in Boolean loop
            for R in Boolean loop
               for I in Channel loop
                  Write_Vector (Project4 (Basis (I), L, R));
               end loop;
            end loop;
         end loop;
      elsif Mode = "transforms" then
         for I in Channel loop
            Write_Vector (Conjugate (Basis (I)));
            Write_Vector (Complex_Conjugate (Basis (I)));
            Write_Vector (Rotate (Basis (I)));
            Write_Vector (Swap_Halves (Basis (I)));
            Write_Vector (Sigma (Basis (I)));
         end loop;
      else
         raise Constraint_Error;
      end if;
   end Static_Probe;

   procedure Run is
      Mode : constant String := Argument (1);
      Buffer : String (1 .. 2049);
      Last, Pos, Count : Natural := 0;
      X, Y : Element;
   begin
      if Mode /= "multiply" and Mode /= "observe" and Mode /= "signature" then
         Static_Probe (Mode);
         return;
      end if;
      while not End_Of_File loop
         if Count = 20_000 then
            raise Constraint_Error;
         end if;
         Get_Line (Buffer, Last);
         if Last = Buffer'Last then
            raise Constraint_Error;
         end if;
         Count := Count + 1;
         Pos := 1;
         if Mode = "signature" then
            if Last /= 64 then
               raise Constraint_Error;
            end if;
            declare
               V : Trit_Vector;
               S, B : Signature;
            begin
               for I in Channel loop
                  if Buffer (I + 1) not in '0' .. '2' then
                     raise Constraint_Error;
                  end if;
                  V (I) := Character'Pos (Buffer (I + 1)) - Character'Pos ('0');
               end loop;
               S := Syndrome (V);
               B := Bucket_Signature (V);
               for R in P.Check_Index loop
                  Put (Character'Val (Character'Pos ('0') + S (R)));
               end loop;
               Put (" ");
               for R in P.Check_Index loop
                  Put (Character'Val (Character'Pos ('0') + B (R)));
               end loop;
               New_Line;
            end;
         else
            Read_Vector (Buffer (1 .. Last), Pos, X);
            if Mode = "multiply" then
               Read_Vector (Buffer (1 .. Last), Pos, Y);
               Finish (Buffer (1 .. Last), Pos);
               Write_Vector (Multiply (X, Y));
            else
               Finish (Buffer (1 .. Last), Pos);
               declare
                  M : constant Moments := Observe (X);
               begin
                  Put_Line (Long_Long_Integer'Image (M.Sum) &
                    " " & Long_Long_Integer'Image (M.Weighted) &
                    " " & Long_Long_Integer'Image (M.Norm2) &
                    " " & Long_Long_Integer'Image (M.Trace) &
                    " " & Long_Long_Integer'Image (M.Trace2));
               end;
            end if;
         end if;
      end loop;
   end Run;
begin
   if Argument_Count /= 1 then
      raise Constraint_Error;
   end if;
   Run;
exception
   when Constraint_Error =>
      Put_Line (Standard_Error, "invalid Dixon input or coefficient overflow");
      Set_Exit_Status (Failure);
end QEC_Dixon_CLI;
