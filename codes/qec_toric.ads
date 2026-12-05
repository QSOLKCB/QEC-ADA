-- SPDX-License-Identifier: MPL-2.0
with QEC_Linear_GF3;
package QEC_Toric is
   Max_Period : constant := 6;
   Max_Cells : constant := Max_Period * Max_Period;
   Max_Sites : constant := 2 * Max_Cells;
   Max_Candidates : constant := 1 + 8 * Max_Sites;
   subtype Period is Positive range 2 .. Max_Period;
   subtype Trit is QEC_Linear_GF3.Trit;
   subtype Vector is QEC_Linear_GF3.Vector;
   subtype Matrix is QEC_Linear_GF3.Matrix;

   -- Indefinite private type: callers must initialize with Prepare (or
   -- copy an existing prepared value). Bare default objects are illegal.
   type Prepared (<>) is private;
   function Prepare (LX, LY : Period) return Prepared;
   function Sites (M : Prepared) return Positive;
   function Checks (M : Prepared; X_Checks : Boolean) return Matrix;
   function Rank_X (M : Prepared) return Natural;
   function Rank_Z (M : Prepared) return Natural;
   function Candidate_Count (M : Prepared) return Natural;
   function Distinct_Count (M : Prepared) return Natural;
   function Ambiguous_Count (M : Prepared) return Natural;

   -- Full redundant syndrome: HX*z followed by -HZ*x.
   function Scalar_Syndrome (M : Prepared; X, Z : Vector) return Vector;
   -- Preserved QADA-103 full-vector cache path, for differential evidence.
   function Cached_Syndrome (M : Prepared; X, Z : Vector) return Vector;
   -- QADA-106: two nonzero terms per component of each site.
   function OPT_Syndrome (M : Prepared; X, Z : Vector) return Vector;

   type Lookup_Status is (Found, Ambiguous, No_Representative);
   type Correction is record
      Status : Lookup_Status := No_Representative;
      Site : Natural range 0 .. Max_Sites := 0;
      X, Z : Trit := 0;
   end record;
   -- No planted errors at this interface; site zero denotes identity.
   function Lookup (M : Prepared; S : Vector) return Correction;

   type Residual_Status is
     (Stabilizer_Equivalent_Success, Nontrivial_Logical, Detected_Unresolved);
   function Classify (M : Prepared; X, Z : Vector) return Residual_Status;

private
   subtype Cell_Index is Positive range 1 .. Max_Cells;
   subtype Site_Index is Positive range 1 .. Max_Sites;
   subtype Slot_Index is Positive range 1 .. Max_Candidates;
   type Check_Storage is array (Cell_Index, Site_Index) of Trit;
   subtype Key is Vector (1 .. Max_Sites);
   type Candidate is record
      Syndrome : Key := (others => 0);
      Site : Natural range 0 .. Max_Sites := 0;
      X, Z : Trit := 0;
      First : Boolean := False;
      Conflict : Boolean := False;
   end record;
   type Candidate_Table is array (Slot_Index) of Candidate;
   type Term is record
      Index : Site_Index := 1;
      Coefficient : Trit := 0;
   end record;
   type Two_Terms is array (Positive range 1 .. 2) of Term;
   type Column_Plan is array (Site_Index) of Two_Terms;
   type Prepared (LX, LY : Period) is record
      -- Internal construction only; no public default-initialized model.
      Ready : Boolean := False;
      HX, HZ : Check_Storage := (others => (others => 0));
      RX, RZ : Natural := 0;
      Count, Distinct, Ambiguities : Natural range 0 .. Max_Candidates := 0;
      Table : Candidate_Table := (others => (others => <>));
      -- Bound to the same immutable HX/HZ snapshot during Prepare.
      X_Terms, Z_Terms : Column_Plan := (others => (others => (others => <>)));
   end record;
end QEC_Toric;
