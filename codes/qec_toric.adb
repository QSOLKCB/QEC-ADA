-- SPDX-License-Identifier: MPL-2.0
with QEC_GF3; use type QEC_GF3.Trit;
with QEC_Linear_GF3; use type QEC_Linear_GF3.Vector;
with QEC_Proof_Kernel;
package body QEC_Toric is
   procedure Require_Ready (M : Prepared) is
   begin
      if not M.Ready then
         raise Constraint_Error with "unprepared toric model";
      end if;
   end Require_Ready;

   function Cells (M : Prepared) return Positive is (M.LX * M.LY);

   function Sites (M : Prepared) return Positive is
   begin
      Require_Ready (M);
      return 2 * Cells (M);
   end Sites;

   function Checks (M : Prepared; X_Checks : Boolean) return Matrix is
      N : constant Positive := Sites (M);
      A : Matrix (1 .. Cells (M), 1 .. N);
   begin
      for R in A'Range (1) loop
         for J in A'Range (2) loop
            A (R, J) := (if X_Checks then M.HX (R, J) else M.HZ (R, J));
         end loop;
      end loop;
      return A;
   end Checks;

   function Rank_X (M : Prepared) return Natural is
   begin
      Require_Ready (M);
      return M.RX;
   end Rank_X;

   function Rank_Z (M : Prepared) return Natural is
   begin
      Require_Ready (M);
      return M.RZ;
   end Rank_Z;

   function Candidate_Count (M : Prepared) return Natural is
   begin
      Require_Ready (M);
      return M.Count;
   end Candidate_Count;

   function Distinct_Count (M : Prepared) return Natural is
   begin
      Require_Ready (M);
      return M.Distinct;
   end Distinct_Count;

   function Ambiguous_Count (M : Prepared) return Natural is
   begin
      Require_Ready (M);
      return M.Ambiguities;
   end Ambiguous_Count;

   procedure Validate (M : Prepared; V : Vector) is
   begin
      if V'First /= 1 or else V'Length /= Sites (M) then
         raise Constraint_Error with "wrong toric vector width";
      end if;
   end Validate;

   function Scalar_Syndrome (M : Prepared; X, Z : Vector) return Vector is
      N : constant Positive := Sites (M);
      C : constant Positive := Cells (M);
      S : Vector (1 .. N) := (others => 0);
   begin
      Validate (M, X);
      Validate (M, Z);
      for R in 1 .. C loop
         for J in 1 .. N loop
            S (R) := S (R) + M.HX (R, J) * Z (J);
            S (C + R) := S (C + R) - M.HZ (R, J) * X (J);
         end loop;
      end loop;
      return S;
   end Scalar_Syndrome;

   function Slot (J : Positive; X, Z : Trit) return Slot_Index is
     (QEC_Proof_Kernel.Slot (J, Integer (X), Integer (Z)));

   function Cached_Syndrome (M : Prepared; X, Z : Vector) return Vector is
      N : constant Positive := Sites (M);
      S : Vector (1 .. N) := (others => 0);
   begin
      Validate (M, X);
      Validate (M, Z);
      for J in 1 .. N loop
         if X (J) /= 0 or else Z (J) /= 0 then
            declare
               K : constant Slot_Index := Slot (J, X (J), Z (J));
            begin
               for R in S'Range loop
                  S (R) := Trit (QEC_Proof_Kernel.Add
                    (Integer (S (R)), Integer (M.Table (K).Syndrome (R))));
               end loop;
            end;
         end if;
      end loop;
      return S;
   end Cached_Syndrome;

   function OPT_Syndrome (M : Prepared; X, Z : Vector) return Vector is
      N : constant Positive := Sites (M);
      S : Vector (1 .. N) := (others => 0);
   begin
      Validate (M, X);
      Validate (M, Z);
      for J in 1 .. N loop
         if X (J) /= 0 then
            for T of M.X_Terms (J) loop
               S (T.Index) := S (T.Index) + T.Coefficient * X (J);
            end loop;
         end if;
         if Z (J) /= 0 then
            for T of M.Z_Terms (J) loop
               S (T.Index) := S (T.Index) + T.Coefficient * Z (J);
            end loop;
         end if;
      end loop;
      return S;
   end OPT_Syndrome;

   function Classify (M : Prepared; X, Z : Vector) return Residual_Status is
      S : constant Vector := Scalar_Syndrome (M, X, Z);
   begin
      for V of S loop
         if V /= 0 then
            return Detected_Unresolved;
         end if;
      end loop;
      if QEC_Linear_GF3.In_Row_Space (Checks (M, True), X)
        and then QEC_Linear_GF3.In_Row_Space (Checks (M, False), Z)
      then
         return Stabilizer_Equivalent_Success;
      end if;
      return Nontrivial_Logical;
   end Classify;

   function Equivalent (M : Prepared; A, B : Candidate) return Boolean is
      N : constant Positive := Sites (M);
      X, Z : Vector (1 .. N) := (others => 0);
   begin
      if A.Site /= 0 then
         X (A.Site) := A.X;
         Z (A.Site) := A.Z;
      end if;
      if B.Site /= 0 then
         X (B.Site) := X (B.Site) - B.X;
         Z (B.Site) := Z (B.Site) - B.Z;
      end if;
      return Classify (M, X, Z) = Stabilizer_Equivalent_Success;
   end Equivalent;

   function Prepare (LX, LY : Period) return Prepared is
      M : Prepared (LX, LY);
      C : constant Positive := LX * LY;
      N : constant Positive := 2 * C;

      function Cell (I, J : Integer) return Positive is
        (QEC_Proof_Kernel.Cell (LX, LY, I, J));

      function Site (I, J, Species : Integer) return Positive is
        (QEC_Proof_Kernel.Site (LX, LY, 2, I, J, Species));

      procedure Add_Candidate (J : Natural; X, Z : Trit) is
         K : constant Slot_Index := M.Count + 1;
         E : Candidate;
         SX, SZ : Vector (1 .. N) := (others => 0);
      begin
         E.Site := J;
         E.X := X;
         E.Z := Z;
         if J /= 0 then
            for R in 1 .. C loop
               declare
                  P : constant QEC_Proof_Kernel.Pair :=
                    QEC_Proof_Kernel.Contribution
                      (Integer (M.HX (R, J)), Integer (M.HZ (R, J)),
                       Integer (X), Integer (Z));
               begin
                  E.Syndrome (R) := Trit (P.SX);
                  E.Syndrome (C + R) := Trit (P.SZ);
               end;
            end loop;
            SX (J) := X;
            SZ (J) := Z;
         end if;
         if E.Syndrome (1 .. N) /= Scalar_Syndrome (M, SX, SZ) then
            raise Program_Error with "toric contribution mismatch";
         end if;
         -- Independently validate the sparse plan on every basis/Pauli
         -- candidate, before publishing the prepared code.
         if E.Syndrome (1 .. N) /= OPT_Syndrome (M, SX, SZ) then
            raise Program_Error with "sparse toric contribution mismatch";
         end if;
         E.First := True;
         for I in 1 .. M.Count loop
            if M.Table (I).First and then M.Table (I).Syndrome = E.Syndrome then
               E.First := False;
               if not M.Table (I).Conflict and then
                 not Equivalent (M, M.Table (I), E)
               then
                  M.Table (I).Conflict := True;
                  M.Ambiguities := M.Ambiguities + 1;
               end if;
               exit;
            end if;
         end loop;
         if E.First then
            M.Distinct := M.Distinct + 1;
         end if;
         M.Table (K) := E;
         -- Validate stored entries against the code's actual check columns,
         -- in addition to the independent scalar-vector check above.
         if J /= 0 then
            for R in 1 .. C loop
               if not QEC_Proof_Kernel.Bound_To_Check
                 (Integer (M.HX (R, J)), Integer (M.HZ (R, J)),
                  Integer (M.Table (K).X), Integer (M.Table (K).Z),
                  (SX => Integer (M.Table (K).Syndrome (R)),
                   SZ => Integer (M.Table (K).Syndrome (C + R))))
               then
                  raise Program_Error with "stored toric contribution not bound";
               end if;
            end loop;
         end if;
         M.Count := K;
      end Add_Candidate;
      Pairing : Trit;
   begin
      -- Scatter each source column into row cell = source + exponent.
      -- HX=[x-1,y-1], HZ=[1-y^-1,x^-1-1].
      -- Negative Laurent exponents are negative ROW shifts. In the
      -- equivalent row-gather formulation their COLUMN offsets are positive.
      for I in 0 .. LX - 1 loop
         for J in 0 .. LY - 1 loop
            M.HX (Cell (I, J), Site (I, J, 0)) := 2;
            M.HX (Cell (I + 1, J), Site (I, J, 0)) := 1;
            M.HX (Cell (I, J), Site (I, J, 1)) := 2;
            M.HX (Cell (I, J + 1), Site (I, J, 1)) := 1;
            M.HZ (Cell (I, J), Site (I, J, 0)) := 1;
            M.HZ (Cell (I, J - 1), Site (I, J, 0)) := 2;
            M.HZ (Cell (I, J), Site (I, J, 1)) := 2;
            M.HZ (Cell (I - 1, J), Site (I, J, 1)) := 1;
         end loop;
      end loop;
      -- Ready is internal until complete preparation returns.
      M.Ready := True;
      M.RX := QEC_Linear_GF3.Rank (Checks (M, True));
      M.RZ := QEC_Linear_GF3.Rank (Checks (M, False));
      if M.RX /= C - 1 or else M.RZ /= C - 1 then
         raise Program_Error with "unexpected toric rank";
      end if;
      for A in 1 .. C loop
         for B in 1 .. C loop
            Pairing := 0;
            for J in 1 .. N loop
               Pairing := Pairing + M.HX (A, J) * M.HZ (B, J);
            end loop;
            if Pairing /= 0 then
               raise Program_Error with "noncommuting toric checks";
            end if;
         end loop;
      end loop;
      -- Each toric column has precisely two nonzero HX and two HZ
      -- entries for periods >= 2. Derive the signed plan from the
      -- admitted matrices, never from a second geometry implementation.
      for J in 1 .. N loop
         declare
            NX, NZ : Natural := 0;
         begin
            for R in 1 .. C loop
               if M.HZ (R, J) /= 0 then
                  if NX = 2 then
                     raise Program_Error with "too many X contributions";
                  end if;
                  NX := NX + 1;
                  M.X_Terms (J) (NX) :=
                    (Index => C + R, Coefficient => -M.HZ (R, J));
               end if;
               if M.HX (R, J) /= 0 then
                  if NZ = 2 then
                     raise Program_Error with "too many Z contributions";
                  end if;
                  NZ := NZ + 1;
                  M.Z_Terms (J) (NZ) :=
                    (Index => R, Coefficient => M.HX (R, J));
               end if;
            end loop;
            if NX /= 2 or else NZ /= 2 then
               raise Program_Error with "unexpected toric column degree";
            end if;
         end;
      end loop;
      Add_Candidate (0, 0, 0);
      for J in 1 .. N loop
         for X in Trit loop
            for Z in Trit loop
               if X /= 0 or else Z /= 0 then
                  if M.Count + 1 /= Slot (J, X, Z) then
                     raise Program_Error with "toric slot order";
                  end if;
                  Add_Candidate (J, X, Z);
               end if;
            end loop;
         end loop;
      end loop;
      return M;
   end Prepare;

   function Lookup (M : Prepared; S : Vector) return Correction is
      N : constant Positive := Sites (M);
   begin
      Validate (M, S);
      for I in 1 .. M.Count loop
         if M.Table (I).First and then M.Table (I).Syndrome (1 .. N) = S then
            if not QEC_Proof_Kernel.May_Return
              (M.Table (I).First, M.Table (I).Syndrome (1 .. N) = S,
               M.Table (I).Conflict)
            then
               return (Status => Ambiguous, others => <>);
            end if;
            return (Status => Found, Site => M.Table (I).Site,
                    X => Trit (QEC_Proof_Kernel.Negate (Integer (M.Table (I).X))),
                    Z => Trit (QEC_Proof_Kernel.Negate (Integer (M.Table (I).Z))));
         end if;
      end loop;
      return (others => <>);
   end Lookup;
end QEC_Toric;
