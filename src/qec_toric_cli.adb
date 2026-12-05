-- SPDX-License-Identifier: MPL-2.0
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Exceptions; use Ada.Exceptions;
with Ada.Text_IO; use Ada.Text_IO;
with QEC_Toric; use QEC_Toric;
procedure QEC_Toric_CLI is
   function Read_Period (S : String) return Period is
   begin
      if S'Length /= 1 or else S (S'First) not in '2' .. '6' then
         raise Constraint_Error with "period must be 2..6";
      end if;
      return Period'Value (S);
   end Read_Period;

   function Read_Vector (S : String; N : Positive) return Vector is
      V : Vector (1 .. N);
   begin
      if S'Length /= N then
         raise Constraint_Error with "wrong toric vector width";
      end if;
      for I in V'Range loop
         if S (S'First + I - 1) not in '0' .. '2' then
            raise Constraint_Error with "invalid trit";
         end if;
         V (I) := Trit'Value (S (S'First + I - 1 .. S'First + I - 1));
      end loop;
      return V;
   end Read_Vector;

   function Image (V : Vector) return String is
      S : String (1 .. V'Length);
   begin
      for I in S'Range loop
         S (I) := Character'Val (Character'Pos ('0') +
                                  Integer (V (V'First + I - 1)));
      end loop;
      return S;
   end Image;

   procedure Put_Number (Name : String; N : Natural) is
      S : constant String := Natural'Image (N);
   begin
      Put_Line (Name & "=" & S (S'First + 1 .. S'Last));
   end Put_Number;

   procedure Put_Matrix (Name : String; A : Matrix) is
      V : Vector (A'Range (2));
   begin
      for R in A'Range (1) loop
         for J in V'Range loop
            V (J) := A (R, J);
         end loop;
         Put_Line (Name & "=" & Image (V));
      end loop;
   end Put_Matrix;

   procedure Run is
      Cmd : constant String := Argument (1);
      LX : constant Period := Read_Period (Argument (2));
      LY : constant Period := Read_Period (Argument (3));
      M : constant Prepared := Prepare (LX, LY);
      N : constant Positive := Sites (M);
   begin
      if Cmd = "inspect" and then Argument_Count = 3 then
         Put_Number ("sites", N);
         Put_Number ("rank_x", Rank_X (M));
         Put_Number ("rank_z", Rank_Z (M));
         Put_Number ("logical", N - Rank_X (M) - Rank_Z (M));
         Put_Number ("candidates", Candidate_Count (M));
         Put_Number ("distinct_keys", Distinct_Count (M));
         Put_Number ("ambiguous_keys", Ambiguous_Count (M));
         Put_Matrix ("hx", Checks (M, True));
         Put_Matrix ("hz", Checks (M, False));
      elsif Cmd = "syndrome" and then Argument_Count = 6 then
         declare
            X : constant Vector := Read_Vector (Argument (5), N);
            Z : constant Vector := Read_Vector (Argument (6), N);
         begin
            if Argument (4) = "scalar" then
               Put_Line (Image (Scalar_Syndrome (M, X, Z)));
            elsif Argument (4) = "cached" then
               Put_Line (Image (Cached_Syndrome (M, X, Z)));
            elsif Argument (4) = "opt" then
               Put_Line (Image (OPT_Syndrome (M, X, Z)));
            else
               raise Constraint_Error with "unknown syndrome path";
            end if;
         end;
      elsif Cmd = "lookup" and then Argument_Count = 4 then
         declare
            S : constant Vector := Read_Vector (Argument (4), N);
            R : constant Correction := Lookup (M, S);
            X, Z : Vector (1 .. N) := (others => 0);
         begin
            Put_Line ("status=" & Lookup_Status'Image (R.Status));
            if R.Status = Found then
               if R.Site /= 0 then
                  X (R.Site) := R.X;
                  Z (R.Site) := R.Z;
               end if;
               Put_Line ("correction_x=" & Image (X));
               Put_Line ("correction_z=" & Image (Z));
            end if;
         end;
      elsif Cmd = "classify" and then Argument_Count = 5 then
         Put_Line (Residual_Status'Image (Classify
           (M, Read_Vector (Argument (4), N), Read_Vector (Argument (5), N))));
      else
         raise Constraint_Error with "invalid toric command or argument count";
      end if;
   end Run;
begin
   if Argument_Count < 3 then
      raise Constraint_Error with
        "usage: inspect LX LY | syndrome LX LY scalar|cached|opt X Z | lookup LX LY S | classify LX LY X Z";
   end if;
   -- Reject malformed command shapes before preparing any model.
   declare
      Cmd : constant String := Argument (1);
   begin
      if not ((Cmd = "inspect" and then Argument_Count = 3)
              or else (Cmd = "syndrome" and then Argument_Count = 6)
              or else (Cmd = "lookup" and then Argument_Count = 4)
              or else (Cmd = "classify" and then Argument_Count = 5))
      then
         raise Constraint_Error with "invalid toric command or argument count";
      end if;
   end;
   Run;
exception
   when E : Constraint_Error =>
      Put_Line (Standard_Error, "invalid toric input: " & Exception_Message (E));
      Set_Exit_Status (Failure);
end QEC_Toric_CLI;
