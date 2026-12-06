-- SPDX-License-Identifier: MPL-2.0
-- Opt-in classical result-boundary laboratory. No trust-ledger access.
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Text_IO; use Ada.Text_IO;
with QEC_Toric;
with QEC_Dixon;
with QEC_Dixon_OPT;
with QEC_Codec;
with QEC_Tomo;
with QEC_Temporal;
with QEC_Hilbert;
with QEC_Recovery_Gate;
with QEC_Resilient_Gate;
procedure QEC_Resilient_CLI is
   package D renames QEC_Dixon;
   package T renames QEC_Tomo;
   package H renames QEC_Hilbert;
   package G renames QEC_Recovery_Gate;
   use type T.Vector;
   use type T.Key;
   use type D.Element;
   use type H.Outcome;
   use type H.Admission;
   use type G.State;
   subtype Input is String (1 .. 36);
   type Fault is (Clean, Single, Cancellation, Combined_Kernel, Quadratic_Kernel,
                  Persistent, Checkpoint, Codec, Temporal, Blocked, Guard, Stale);

   function Trit (C : Character) return T.P.Trit is
   begin
      if C not in '0' .. '2' then
         raise Constraint_Error with "invalid trit";
      end if;
      return Character'Pos (C) - Character'Pos ('0');
   end Trit;

   function Read_Vector (S : String) return T.Vector is
      V : T.Vector;
   begin
      if S'Length /= 64 then
         raise Constraint_Error;
      end if;
      for I in T.Channel loop
         V (I) := Trit (S (S'First + I));
      end loop;
      return V;
   end Read_Vector;

   function Image (V : T.Vector) return H.Payload is
      S : H.Payload;
   begin
      for I in T.Channel loop
         S (I + 1) := Character'Val (Character'Pos ('0') + V (I));
      end loop;
      return S;
   end Image;

   function Flag (V : Boolean) return String is (if V then "1" else "0");

   procedure Mutate (V : in out T.Vector; F : Fault) is
      procedure Change (I : T.Channel; A : T.P.Trit) is
      begin
         V (I) := (V (I) + A) mod 3;
      end Change;
   begin
      case F is
         when Single | Persistent | Checkpoint => Change (0, 1);
         when Cancellation =>
            Change (0, 1); Change (1, 2);
         when Combined_Kernel =>
            Change (0, 1); Change (10, 1); Change (20, 1);
         when Quadratic_Kernel =>
            -- Difference of the previously observed triple/pair alias.
            Change (0, 1); Change (1, 1); Change (3, 1);
            Change (50, 1); Change (51, 2);
         when others => null;
      end case;
   end Mutate;

   procedure Run (Optimized : Boolean) is
      Model : constant QEC_Toric.Prepared := QEC_Toric.Prepare (3, 3);
      Product_Plan : constant QEC_Dixon_OPT.Plan := QEC_Dixon_OPT.Prepare;
      Temporal_Plan : constant QEC_Temporal.Plan := QEC_Temporal.Prepare;
      N : H.Network;
      Line : String (1 .. 140);
      Last, Count : Natural := 0;
      Previous : T.Vector := [others => 0];

      function Compute (Data : Input; Use_OPT : Boolean) return T.Vector is
         X, Z : QEC_Toric.Vector (1 .. 18);
         A, B : D.Element := [others => 0];
         Product : D.Element;
         S : QEC_Toric.Vector (1 .. 18);
         V : T.Vector;
      begin
         for I in X'Range loop
            X (I) := QEC_Toric.Trit (Trit (Data (I)));
            Z (I) := QEC_Toric.Trit (Trit (Data (18 + I)));
            A (I - 1) := Long_Long_Integer (X (I));
            B (31 + I) := Long_Long_Integer (Z (I));
         end loop;
         if Use_OPT then
            S := QEC_Toric.OPT_Syndrome (Model, X, Z);
            Product := QEC_Dixon_OPT.Multiply (Product_Plan, A, B);
         else
            S := QEC_Toric.Scalar_Syndrome (Model, X, Z);
            Product := D.Multiply (A, B);
         end if;
         for I in S'Range loop
            V (I - 1) := T.P.Trit (S (I));
         end loop;
         for I in 0 .. 45 loop
            V (18 + I) := T.P.Trit (Product (I) mod 3);
         end loop;
         return V;
      end Compute;

      procedure Validate (V : T.Vector; F : Fault; Wire_OK, Obs_OK : out Boolean) is
         Coefficients : D.Element;
         Decoded : D.Element;
         O : QEC_Temporal.Observations;
         Rebuilt : T.Vector;
         Consistent : Boolean;
      begin
         for I in T.Channel loop
            Coefficients (I) := Long_Long_Integer (V (I));
         end loop;
         declare
            W : constant String := QEC_Codec.Encode (Coefficients, QEC_Codec.Adaptive);
         begin
            begin
               Decoded := QEC_Codec.Decode
                 ((if F = Codec then W (W'First .. W'Last - 1) else W),
                  QEC_Codec.Adaptive);
               Wire_OK := Decoded = Coefficients and then
                 QEC_Codec.Unpack_Trits (QEC_Codec.Pack_Trits (V)) = V;
            exception
               when Constraint_Error => Wire_OK := False;
            end;
         end;
         O := QEC_Temporal.Observe (V);
         if F = Temporal then
            -- Change only the repeated scalar row of frame one. All
            -- cyclic observations must have identical scalar sums.
            O (1) := O (1) - O (1) mod 3 + (O (1) mod 3 + 1) mod 3;
         end if;
         QEC_Temporal.Reconstruct (Temporal_Plan, O, Rebuilt, Consistent);
         Obs_OK := Consistent and then Rebuilt = V;
      end Validate;

   begin
      while not End_Of_File loop
         if Count = 1200 then
            raise Constraint_Error with "job limit";
         end if;
         Get_Line (Line, Last);
         -- two fault digits, one structural guard flag, two snapshots
         -- and the independently evaluated 64-trit projection.
         if Last /= 139 or else Line (1) not in '0' .. '1' or else
           Line (2) not in '0' .. '9' or else Line (3) not in '0' .. '1'
         then
            raise Constraint_Error with "invalid job framing";
         end if;
         Count := Count + 1;
         declare
            F : constant Fault := Fault'Val
              (10 * (Character'Pos (Line (1)) - Character'Pos ('0')) +
               Character'Pos (Line (2)) - Character'Pos ('0'));
            Data : constant Input := Line (4 .. 39);
            Saved : constant Input := Line (40 .. 75);
            Expected : constant T.Vector := Read_Vector (Line (76 .. 139));
            Guard_Clear : constant Boolean := Line (3) = '1';
            Checkpoint_OK : constant Boolean := Data = Saved;
            V : T.Vector := Compute (Data, Optimized);
            Wire_OK, Obs_OK, Initial_OK, Final_OK, Route_OK : Boolean := False;
            Scalar_Miss, Combined_Miss, Quadratic_Miss : Boolean;
            State : G.State := G.Valid;
            Retried : Boolean := False;
            R : H.Route;
            Source : constant H.Channel := 3 * Trit (Data (1)) + Trit (Data (2));
            Target : constant H.Channel := 3 * Trit (Data (3)) + Trit (Data (4));
            Admission : H.Admission;
            Released : Boolean;
            Returned : H.Payload;
         begin
            -- Validate both snapshots, even when no recovery is needed.
            for C of Saved loop
               if C not in '0' .. '2' then
                  raise Constraint_Error;
               end if;
            end loop;
            declare
               Original : constant T.Vector := V;
            begin
               if F = Stale then
                  V := Previous;
               else
                  Mutate (V, F);
               end if;
               Previous := Original;
            end;
            Scalar_Miss := T.Signature (V, T.Scalar) = T.Signature (Expected, T.Scalar);
            Combined_Miss := T.Signature (V, T.Combined) = T.Signature (Expected, T.Combined);
            Quadratic_Miss := T.Signature (V, T.Quadratic) = T.Signature (Expected, T.Quadratic);
            Validate (V, F, Wire_OK, Obs_OK);
            Initial_OK := V = Expected and then Wire_OK and then Obs_OK;
            State := G.Step (State, Checkpoint_OK, Initial_OK);
            if State = G.Suspect then
               State := G.Step (State, Checkpoint_OK, False);
               if State = G.Recovering then
                  Retried := True;
                  V := Compute (Saved, False);
                  if F = Persistent then
                     Mutate (V, F);
                  end if;
                  Validate (V, Clean, Wire_OK, Obs_OK);
                  State := G.Step (State, Checkpoint_OK,
                                   V = Expected and then Wire_OK and then Obs_OK);
               end if;
            end if;
            Final_OK := G.Publish (State, V = Expected);
            if Final_OK and Checkpoint_OK and Wire_OK and Obs_OK and Guard_Clear then
               if F = Blocked then
                  H.Configure (N, 63, 0, 2);
               end if;
               R := H.Find (N, Source, Target, H.Dijkstra);
               if R.Status = H.Found and then H.Valid_Path (N, Source, Target, R) then
                  H.Reserve (N, Source, Target, R, Count, Image (V), Admission);
                  if Admission /= H.Accepted then
                     raise Program_Error with "unexpected route admission failure";
                  end if;
                  H.Release (N, Count, Released, Returned);
                  Route_OK := Released and then Returned = Image (V);
               end if;
               if F = Blocked then
                  H.Configure (N, 63, H.Mask'Last, 2);
               end if;
            end if;
            declare
               C : constant H.Coverage := H.Inspect (N);
            begin
               if C.Active /= 0 or C.Used /= 0 or C.Leakage /= 0 or C.Debt /= 0 then
                  raise Program_Error with "route resource leak";
               end if;
            end;
            Put (Flag (not Scalar_Miss) & Flag (not Combined_Miss) &
                 Flag (not Quadratic_Miss) & Flag (Initial_OK) &
                 Flag (Retried) & Flag (Checkpoint_OK) &
                 Flag (Wire_OK) & Flag (Obs_OK) & Flag (Route_OK) & Flag (Guard_Clear));
            if QEC_Resilient_Gate.May_Publish
              (Final_OK, Checkpoint_OK, Wire_OK, Obs_OK, Route_OK, Guard_Clear)
            then
               Put (" ACCEPTED " & Image (V));
               Put (Natural'Image (R.Cost) & Natural'Image (R.Length));
               for I in 1 .. R.Length loop
                  Put (H.Channel'Image (R.Nodes (I)));
               end loop;
               New_Line;
            else
               Put_Line (" REFUSED");
            end if;
         end;
      end loop;
   end Run;
begin
   if Argument_Count /= 1 then
      raise Constraint_Error;
   end if;
   if Argument (1) = "scalar" then
      Run (False);
   elsif Argument (1) = "opt" then
      Run (True);
   elsif Argument (1) = "gate" then
      for I in 0 .. 63 loop
         Put_Line (Flag (QEC_Resilient_Gate.May_Publish
           (I mod 2 = 1, I / 2 mod 2 = 1, I / 4 mod 2 = 1,
            I / 8 mod 2 = 1, I / 16 mod 2 = 1, I / 32 mod 2 = 1)));
      end loop;
   else
      raise Constraint_Error;
   end if;
exception
   when Constraint_Error | End_Error =>
      Put_Line (Standard_Error, "invalid resilient laboratory input");
      Set_Exit_Status (Failure);
end QEC_Resilient_CLI;
