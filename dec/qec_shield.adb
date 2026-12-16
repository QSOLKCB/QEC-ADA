--  SPDX-License-Identifier: MPL-2.0
package body QEC_Shield is
   Q : constant := 32_768;
   Quarter : constant array (0 .. 8) of Wide :=
     [32_768, 32_138, 30_274, 27_246, 23_170, 18_205, 12_540, 6393, 0];

   function Cos_Table (Phase : Integer) return Wide is
      J : constant Natural := Phase mod 32;
   begin
      case J is
         when 0 .. 8   => return Quarter (J);
         when 9 .. 16  => return -Quarter (16 - J);
         when 17 .. 24 => return -Quarter (J - 16);
         when others   => return Quarter (32 - J);
      end case;
   end Cos_Table;

   function Rounded (V : Wide; D : Positive) return Wide is
     ((V + (if V >= 0 then 1 else -1) * Wide (D / 2)) / Wide (D));

   function Dot (A, B : Vector) return Wide is
      Total : Wide := 0;
   begin
      for I in Axis loop
         Total := Total + A (I) * B (I);
      end loop;
      return Total;
   end Dot;

   function Norm (A : Vector) return Wide is (Dot (A, A));

   function "+" (A, B : Vector) return Vector is
     ([for I in Axis => A (I) + B (I)]);

   function "-" (A : Vector) return Vector is
     ([for I in Axis => -A (I)]);

   --  Enumerate the 112 signed pairs and 128 even half-sign patterns.
   type Facet is record
      Score : Wide := -1;
      Root  : Vector := Zero;
   end record;

   function Worst (V : Vector) return Facet is
      Best : Facet;
      R    : Vector;
      procedure Visit is
         D : constant Wide := Dot (V, R);
      begin
         if D > Best.Score or else (D = Best.Score and then R < Best.Root) then
            Best := (D, R);
         end if;
      end Visit;
   begin
      for I in Axis loop
         for J in I + 1 .. Axis'Last loop
            for A in 0 .. 1 loop
               for B in 0 .. 1 loop
                  R := Zero;
                  R (I) := Wide (4 * A - 2);
                  R (J) := Wide (4 * B - 2);
                  Visit;
               end loop;
            end loop;
         end loop;
      end loop;
      for Mask in 0 .. 127 loop
         R (8) := 1;
         for I in 1 .. 7 loop
            R (I) := (if (Mask / 2 ** (I - 1)) mod 2 = 0 then 1 else -1);
            R (8) := R (8) * R (I);
         end loop;
         Visit;
      end loop;
      return Best;
   end Worst;

   --  Largest integer component whose square fits the radial allocation.
   function Scaled (V : Vector; Energy : Wide) return Vector is
      N : constant Wide := Norm (V);
      Result : Vector := Zero;
   begin
      if N = 0 then
         return Zero;
      end if;
      for I in Axis loop
         declare
            Low  : Wide := 0;
            High : Wide := 4097;
            Cap  : constant Wide := V (I) ** 2 * Energy / N;
         begin
            while High - Low > 1 loop
               declare
                  Mid : constant Wide := (Low + High) / 2;
               begin
                  if Mid * Mid <= Cap then
                     Low := Mid;
                  else
                     High := Mid;
                  end if;
               end;
            end loop;
            Result (I) := (if V (I) < 0 then -Low else Low);
         end;
      end loop;
      return Result;
   end Scaled;

   procedure Steer (D : in out Decision; Budget : Limit) is
      type Rank is array (1 .. 3) of Wide;
      Best : Rank := [others => Wide'Last];
      procedure Consider (Drive : Vector; Id : Natural) is
         Residual : constant Vector := D.Prediction + Drive;
         Key : constant Rank := [Worst (Residual).Score, Norm (Residual), Norm (Drive)];
      begin
         if Key < Best then
            Best := Key;
            D.Shield := Drive;
            D.Choice := Id;
         end if;
      end Consider;
   begin
      if Norm (D.Prediction) <= Budget ** 2 then
         D.Counter := -D.Prediction;
         D.Shield := D.Counter;
         return;
      end if;
      D.Counter := Scaled (-D.Prediction, Budget ** 2);
      declare
         Cap : constant Wide := Norm (D.Counter);
         Face : constant Vector := Scaled (-Worst (D.Prediction).Root, Cap);
      begin
         Consider (D.Counter, 0);
         Consider (Face, 1);
         Consider (Scaled (D.Counter + Face, Cap), 2);
      end;
   end Steer;

   procedure Clear (History : out State) is
   begin
      History := (others => <>);
   end Clear;

   procedure Step (History : in out State; Reading : Sample;
                   Ahead : Horizon; Budget : Limit; Answer : out Decision) is
      Peak : Wide := -1;
   begin
      Answer := (others => <>);
      History.Data (0 .. 30) := History.Data (1 .. 31);
      History.Data (31) := Reading;
      History.Count := Natural'Min (32, History.Count + 1);
      if History.Count < 32 then
         return;
      end if;
      for V of History.Data loop
         Answer.Energy := Answer.Energy + Norm (V);
      end loop;
      for B in 1 .. 4 loop
         declare
            C, S : Vector := Zero;
            Power : Wide;
         begin
            for T in History.Data'Range loop
               for I in Axis loop
                  C (I) := C (I) + Cos_Table (T * B) * History.Data (T)(I);
                  S (I) := S (I) + Cos_Table (T * B - 8) * History.Data (T)(I);
               end loop;
            end loop;
            for I in Axis loop
               C (I) := Rounded (C (I), 16 * Q);
               S (I) := Rounded (S (I), 16 * Q);
            end loop;
            Power := Norm (C) + Norm (S);
            if Power > Peak then
               Peak := Power;
               Answer.Frequency := B;
               Answer.Cosine := C;
               Answer.Sine := S;
            end if;
         end;
      end loop;
      Answer.Mode := Hold;
      if Peak < 512 ** 2 or else 160 * Peak < 6 * Answer.Energy then
         return;
      end if;
      Answer.Mode := Lock;
      declare
         J : constant Natural := Answer.Frequency * (31 + Ahead);
      begin
         for I in Axis loop
            Answer.Prediction (I) := Rounded
              (Answer.Cosine (I) * Cos_Table (J) + Answer.Sine (I) * Cos_Table (J - 8), Q);
         end loop;
      end;
      Steer (Answer, Budget);
   end Step;
end QEC_Shield;
