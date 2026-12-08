-- SPDX-License-Identifier: MPL-2.0
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Text_IO; use Ada.Text_IO;
with Ada.Strings; use Ada.Strings;
with Ada.Strings.Fixed; use Ada.Strings.Fixed;
with Qec_Four_State; use Qec_Four_State;

procedure Qec_Four_State_Cli is
   function N (I : Positive) return Natural is
      S : constant String := Argument (I);
   begin
      if S'Length /= 1 or else S (S'First) not in '0' .. '3' then
         raise Constraint_Error with "expected canonical symbol 0..3";
      end if;
      return Character'Pos (S (S'First)) - Character'Pos ('0');
   end N;
   function W (I : Positive) return Word is
      S : constant String := Argument (I);
   begin
      if S'Length = 0 or S'Length > 20 then
         raise Constraint_Error;
      end if;
      for C of S loop
         if C not in '0' .. '9' then
            raise Constraint_Error;
         end if;
      end loop;
      return Word'Value (S);
   end W;
   procedure Num (V : Natural) is
   begin
      Put (" " & Trim (Natural'Image (V), Both));
   end Num;
   procedure Word_Num (V : Word) is
   begin
      Put (" " & Trim (Word'Image (V), Both));
   end Word_Num;
   procedure Emit (O : Field_Op) is
   begin
      Num (Phase'Pos (O.P)); Num (GF4'Pos (O.A)); Num (GF4'Pos (O.B));
   end Emit;
   procedure Emit (O : Cyclic_Op) is
   begin
      Num (Phase'Pos (O.P)); Num (Z4'Pos (O.A)); Num (Z4'Pos (O.B));
   end Emit;
   procedure Emit (O : Pauli_Op) is
   begin
      Num (Phase'Pos (O.P)); Num (Bits'Pos (O.X)); Num (Bits'Pos (O.Z));
   end Emit;
   procedure Emit (A : Action) is
   begin
      Num (Phase'Pos (A.P)); Num (Bits'Pos (A.Target));
   end Emit;
   function F (I : Natural) return Field_Op is
     (Phase'Val (I / 16), GF4'Val ((I / 4) mod 4), GF4'Val (I mod 4));
   function C (I : Natural) return Cyclic_Op is
     (Phase'Val (I / 16), Z4'Val ((I / 4) mod 4), Z4'Val (I mod 4));
   function P (I : Natural) return Pauli_Op is
     (Phase'Val (I / 16), Bits'Val ((I / 4) mod 4), Bits'Val (I mod 4));
   function Index_Of (I : Positive) return Natural is
     (16 * N (I) + 4 * N (I + 1) + N (I + 2));

   procedure Dump is
      A, B : Word;
   begin
      for I in 0 .. 3 loop
         Put ("trace gf4.v1"); Num (I); Num (Boolean'Pos (Trace (GF4'Val (I)))); New_Line;
         if I /= 0 then
            Put ("inverse gf4.v1"); Num (I); Num (GF4'Pos (Inv (GF4'Val (I)))); New_Line;
         end if;
         if I mod 2 = 1 then
            Put ("inverse z4.v1"); Num (I); Num (Z4'Pos (Inv (Z4'Val (I)))); New_Line;
         end if;
         for J in 0 .. 3 loop
            Put ("pair gf4.v1"); Num (I); Num (J);
            Num (GF4'Pos (Add (GF4'Val (I), GF4'Val (J))));
            Num (GF4'Pos (Mul (GF4'Val (I), GF4'Val (J)))); New_Line;
            Put ("pair z4.v1"); Num (I); Num (J);
            Num (Z4'Pos (Add (Z4'Val (I), Z4'Val (J))));
            Num (Z4'Pos (Mul (Z4'Val (I), Z4'Val (J)))); New_Line;
            for K in Lane loop
               A := Qec_Four_State.Put (0, K, GF4'Val (I));
               B := Qec_Four_State.Put (0, K, GF4'Val (J));
               Put ("lane gf4.v1"); Num (Natural (K)); Num (I); Num (J);
               Word_Num (A); Word_Num (B);
               Num (GF4'Pos (Get (A, K)));
               Word_Num (Packed_Add (A, B)); Word_Num (Packed_Mul (A, B)); New_Line;
            end loop;
         end loop;
      end loop;
      for I in 0 .. 63 loop
         Put ("map gf4.v1"); Num (I); Emit (To_Pauli (F (I)));
         Emit (To_Field (To_Pauli (F (I)))); New_Line;
         for J in Bits loop
            Put ("act gf4.v1"); Num (I); Num (Bits'Pos (J)); Emit (Apply (F (I), J)); New_Line;
            Put ("act z4.v1"); Num (I); Num (Bits'Pos (J)); Emit (Apply (C (I), J)); New_Line;
            Put ("act pauli.v1"); Num (I); Num (Bits'Pos (J)); Emit (Apply (P (I), J)); New_Line;
         end loop;
         for J in 0 .. 63 loop
            Put ("compose gf4.v1"); Num (I); Num (J); Emit (Compose (F (I), F (J))); New_Line;
            Put ("compose z4.v1"); Num (I); Num (J); Emit (Compose (C (I), C (J))); New_Line;
            Put ("compose pauli.v1"); Num (I); Num (J); Emit (Compose (P (I), P (J))); New_Line;
         end loop;
      end loop;
   end Dump;
begin
   if Argument_Count = 1 and then Argument (1) = "dump" then
      Dump;
   elsif Argument_Count = 4 and then Argument (1) = "word"
     and then Argument (2) = "gf4.v1"
   then
      Word_Num (Packed_Add (W (3), W (4)));
      Word_Num (Packed_Mul (W (3), W (4))); New_Line;
   elsif Argument_Count = 3 and then Argument (1) = "inverse" then
      if Argument (2) = "gf4.v1" then
         Num (GF4'Pos (Inv (GF4'Val (N (3))))); New_Line;
      elsif Argument (2) = "z4.v1" then
         Num (Z4'Pos (Inv (Z4'Val (N (3))))); New_Line;
      else
         raise Constraint_Error;
      end if;
   elsif Argument_Count = 9 and then Argument (1) = "compose"
     and then Argument (2) = Argument (6)
   then
      if Argument (2) = "gf4.v1" then
         Emit (Compose (F (Index_Of (3)), F (Index_Of (7))));
      elsif Argument (2) = "z4.v1" then
         Emit (Compose (C (Index_Of (3)), C (Index_Of (7))));
      elsif Argument (2) = "pauli.v1" then
         Emit (Compose (P (Index_Of (3)), P (Index_Of (7))));
      else
         raise Constraint_Error;
      end if;
      New_Line;
   else
      raise Constraint_Error with "invalid request or mixed model";
   end if;
exception
   when others =>
      Put_Line (Standard_Error, "REFUSED: invalid request");
      Set_Exit_Status (Failure);
end Qec_Four_State_Cli;
