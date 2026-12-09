-- SPDX-License-Identifier: MPL-2.0
package body Qec_Lattice_603 is
   use type Qec_Four_State.Word;

   function Side (S : Shape) return Positive is
     (case S is when S3 => 3, when S5 => 5, when S8 => 8);
   function Width (K : Encoding) return Positive is
     (case K is when GF4_Symbol => 2, when Pauli_Label => 4);
   function Cells (S : Shape) return Positive is (Side (S) ** 3);
   function Payload_Count (S : Shape; K : Encoding) return Positive is
     ((Cells (S) * Width (K) + 63) / 64);
   function Mask_Count (S : Shape) return Positive is ((Cells (S) + 63) / 64);

   function Index_Of (S : Shape; X, Y, Z : Natural) return Natural is
      N : constant Positive := Side (S);
   begin
      if X >= N or Y >= N or Z >= N then
         raise Constraint_Error with "coordinate outside lattice";
      end if;
      return X + N * Y + N * N * Z;
   end Index_Of;

   procedure Check_Lengths (S : Shape; K : Encoding;
                            P_First, P_Length, M_First, M_Length : Natural) is
   begin
      if P_First /= 1 or M_First /= 1 or
        P_Length /= Payload_Count (S, K) or M_Length /= Mask_Count (S)
      then
         raise Constraint_Error with "noncanonical array bounds";
      end if;
   end Check_Lengths;

   function Low_Mask (Count : Natural) return Word is
     (if Count = 0 then Word'Last else 2 ** Count - 1);

   function Present (M : Words; I : Natural) return Boolean is
     (((M (1 + I / 64) / 2 ** (I mod 64)) and 1) /= 0);

   function Value (K : Encoding; P : Words; I : Natural) return Natural is
   begin
      if K = GF4_Symbol then
         return Qec_Four_State.GF4'Pos
           (Qec_Four_State.Get (P (1 + I / 32), Qec_Four_State.Lane (I mod 32)));
      end if;
      return Natural ((P (1 + I / 16) / 2 ** (4 * (I mod 16))) and 15);
   end Value;

   procedure Store (K : Encoding; P, M : in out Words; I, V : Natural) is
      W : constant Positive := 1 + I / 16;
      Scale : constant Word := 2 ** (4 * (I mod 16));
   begin
      if K = GF4_Symbol then
         P (1 + I / 32) := Qec_Four_State.Put
           (P (1 + I / 32), Qec_Four_State.Lane (I mod 32),
            Qec_Four_State.GF4'Val (V));
      else
         P (W) := (P (W) and not (15 * Scale)) or (Word (V) * Scale);
      end if;
      M (1 + I / 64) := M (1 + I / 64) or 2 ** (I mod 64);
   end Store;

   procedure Validate (S : Shape; K : Encoding; P, M : Words) is
   begin
      Check_Lengths (S, K, P'First, P'Length, M'First, M'Length);
      if (P (P'Last) and not Low_Mask ((Cells (S) * Width (K)) mod 64)) /= 0 or
        (M (M'Last) and not Low_Mask (Cells (S) mod 64)) /= 0
      then
         raise Constraint_Error with "nonzero padding";
      end if;
      for I in 0 .. Cells (S) - 1 loop
         if not Present (M, I) and then Value (K, P, I) /= 0 then
            raise Constraint_Error with "nonzero absent cell";
         end if;
      end loop;
   end Validate;

   type Coord is array (Natural range 0 .. 2) of Natural;
   type Axis_Order is array (Natural range 0 .. 2) of Natural;
   type Orders is array (Natural range 0 .. 5) of Axis_Order;
   Permutations : constant Orders :=
     [[0, 1, 2], [0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]];

   procedure Transform (S : Shape; K : Encoding; T : Symmetry;
                        P, M : Words; Result_P, Result_M : out Words) is
      N : constant Positive := Side (S);
      C, D : Coord;
      J : Natural;
   begin
      Validate (S, K, P, M);
      Check_Lengths (S, K, Result_P'First, Result_P'Length,
                     Result_M'First, Result_M'Length);
      Result_P := [others => 0];
      Result_M := [others => 0];
      for I in 0 .. Cells (S) - 1 loop
         if Present (M, I) then
            C := [I mod N, (I / N) mod N, I / (N * N)];
            for A in 0 .. 2 loop
               D (A) := C (Permutations (T / 8) (A));
               if ((T mod 8) / 2 ** A) mod 2 = 1 then
                  D (A) := N - 1 - D (A);
               end if;
            end loop;
            J := Index_Of (S, D (0), D (1), D (2));
            Store (K, Result_P, Result_M, J, Value (K, P, I));
         end if;
      end loop;
   end Transform;

   procedure Project (Target : Shape; K : Encoding; P, M : Words;
                      Result_P, Result_M : out Words) is
      N : constant Positive := Side (Target);
      X, Y, Z, J : Natural;
   begin
      if Target = S8 then
         raise Constraint_Error with "projection target must be 3 or 5";
      end if;
      Validate (S8, K, P, M);
      Check_Lengths (Target, K, Result_P'First, Result_P'Length,
                     Result_M'First, Result_M'Length);
      Result_P := [others => 0];
      Result_M := [others => 0];
      for I in 0 .. Cells (Target) - 1 loop
         X := I mod N;
         Y := (I / N) mod N;
         Z := I / (N * N);
         J := Index_Of (S8, (7 * X) / (N - 1), (7 * Y) / (N - 1), (7 * Z) / (N - 1));
         if Present (M, J) then
            Store (K, Result_P, Result_M, I, Value (K, P, J));
         end if;
      end loop;
   end Project;
end Qec_Lattice_603;
