-- SPDX-License-Identifier: MPL-2.0
with QEC_Strowger;
package body QEC_Hilbert is
   function Singleton (I : Channel) return Mask is (2 ** I);

   function Back_Mask (M : Mask) return Integer is
   begin
      for I in Channel loop
         if M = Singleton (I) then
            return I;
         end if;
      end loop;
      return -1;
   end Back_Mask;

   function Prefix (I : Channel; L : P.Level) return Channel is
     (I / P.Carrier (6 - L));

   function Flip (I : Channel; A : Axis) return Channel is
      B : constant Positive := 2 ** A;
   begin
      return (if (I / B) mod 2 = 0 then I + B else I - B);
   end Flip;

   function Axis_Open (N : Network; A : Axis) return Boolean is
     ((N.Axes / (2 ** A)) mod 2 = 1);

   function Edge_Cost (N : Network; S, T : Channel) return Natural is
   begin
      for A in Axis loop
         if Axis_Open (N, A) and then Flip (S, A) = T then
            return A + 1;
         end if;
      end loop;
      return 0;
   end Edge_Cost;

   function Node_Open (N : Network; I : Channel) return Boolean is
     ((N.Enabled and Singleton (I)) /= 0);

   function Usable (N : Network; S, T : Channel) return Boolean is
     (P.May_Use (Edge_Cost (N, S, T) /= 0, N.Guards (S, T),
                 Node_Open (N, S) and Node_Open (N, T), N.Uses (S, T), N.Limit));

   procedure Configure (N : in out Network; Axes : Axis_Mask;
                        Enabled : Mask; Limit : P.Capacity) is
   begin
      for Item of N.Slots loop
         if Item.Active then
            raise Constraint_Error with "cannot reconfigure occupied network";
         end if;
      end loop;
      for I in Channel loop
         for J in Channel loop
            if N.Uses (I, J) /= 0 then
               raise Program_Error with "capacity leak before reconfiguration";
            end if;
         end loop;
      end loop;
      N.Axes := Axes;
      N.Enabled := Enabled;
      N.Limit := Limit;
      N.Guards := (others => (others => True));
      N.Uses := (others => (others => 0));
   end Configure;

   procedure Set_Guard (N : in out Network; S, T : Channel; Open : Boolean) is
   begin
      if Edge_Cost (N, S, T) = 0 then
         raise Constraint_Error with "guard requires existing directed link";
      end if;
      N.Guards (S, T) := Open;
   end Set_Guard;

   function Find (N : Network; S, T : Channel; M : Algorithm) return Route is
      R : Route;
      type Distances is array (Channel) of Natural;
      type Marks is array (Channel) of Boolean;
      type Predecessors is array (Channel) of Channel;
      Dist : Distances := (others => 10_000);
      Seen : Marks := (others => False);
      Prev : Predecessors := (others => 0);
      Queue : Path_Array := (others => 0);
      Head, Tail : Natural := 1;
      U : Channel := S;
      Best, C, Candidate : Natural;
      Got : Boolean;
   begin
      -- Disabled axes partition the reference hypercube structurally.
      for A in Axis loop
         if not Axis_Open (N, A) and then
           (S / (2 ** A)) mod 2 /= (T / (2 ** A)) mod 2
         then
            return R;
         end if;
      end loop;
      R.Status := Blocked;
      if not Node_Open (N, S) or else not Node_Open (N, T) then
         return R;
      end if;
      if M in Flat | First_Free then
         R.Nodes (1) := S;
         R.Length := 1;
         while U /= T loop
            R.Explored := R.Explored + 1;
            Got := False;
            declare
               use QEC_Strowger;
               Banks : array (1 .. 2) of Bank := (others => (others => Busy));
               Chosen : Natural;
               A_Chosen : Axis := 0;
            begin
               for A in Axis loop
                  if (U / (2 ** A)) mod 2 /= (T / (2 ** A)) mod 2 then
                     if M = Flat then
                        A_Chosen := A;
                        Got := Usable (N, U, Flip (U, A));
                        exit;
                     elsif Usable (N, U, Flip (U, A)) then
                        Banks (A / 4 + 1) (A mod 4 + 1) := Free;
                     end if;
                  end if;
               end loop;
               if M = First_Free then
                  for B in Banks'Range loop
                     Chosen := QEC_Strowger.First_Free (Banks (B));
                     if Chosen /= 0 then
                        A_Chosen := 4 * (B - 1) + Chosen - 1;
                        Got := True;
                        exit;
                     end if;
                  end loop;
               end if;
               if not Got then
                  return (Status => Greedy_Blocked, Explored => R.Explored, others => <>);
               end if;
               R.Cost := R.Cost + A_Chosen + 1;
               U := Flip (U, A_Chosen);
               R.Length := R.Length + 1;
               R.Nodes (R.Length) := U;
            end;
         end loop;
         R.Explored := R.Explored + 1;
         R.Status := Found;
         return R;
      end if;

      Dist (S) := 0;
      Queue (1) := S;
      if M = BFS then
         while Head <= Tail loop
            U := Queue (Head);
            Head := Head + 1;
            R.Explored := R.Explored + 1;
            exit when U = T;
            for V in Channel loop
               if Dist (V) = 10_000 and then Usable (N, U, V) then
                  Dist (V) := Dist (U) + 1;
                  Prev (V) := U;
                  Tail := Tail + 1;
                  Queue (Tail) := V;
               end if;
            end loop;
         end loop;
      else
         for Iteration in Channel loop
            Best := 10_000;
            Got := False;
            for V in Channel loop
               if not Seen (V) and then Dist (V) < Best then
                  Best := Dist (V);
                  U := V;
                  Got := True;
               end if;
            end loop;
            exit when not Got;
            Seen (U) := True;
            R.Explored := R.Explored + 1;
            exit when U = T;
            for V in Channel loop
               if not Seen (V) and then Usable (N, U, V) then
                  C := Edge_Cost (N, U, V);
                  Candidate := Dist (U) + C;
                  if Candidate < Dist (V) then
                     Dist (V) := Candidate;
                     Prev (V) := U;
                  end if;
               end if;
            end loop;
         end loop;
      end if;
      if Dist (T) = 10_000 then
         return R;
      end if;
      U := T;
      loop
         R.Length := R.Length + 1;
         Queue (R.Length) := U;
         exit when U = S;
         R.Cost := R.Cost + Edge_Cost (N, Prev (U), U);
         U := Prev (U);
      end loop;
      for I in 1 .. R.Length loop
         R.Nodes (I) := Queue (R.Length - I + 1);
      end loop;
      R.Status := Found;
      return R;
   end Find;

   function Valid_Path (N : Network; S, T : Channel; R : Route) return Boolean is
      type Marks is array (Channel) of Boolean;
      Seen : Marks := (others => False);
      Cost : Natural := 0;
   begin
      if R.Status /= Found or else R.Length = 0 or else
        R.Nodes (1) /= S or else R.Nodes (R.Length) /= T
      then
         return False;
      end if;
      for I in 1 .. R.Length loop
         if Seen (R.Nodes (I)) or else not Node_Open (N, R.Nodes (I)) then
            return False;
         end if;
         Seen (R.Nodes (I)) := True;
         if I > 1 then
            if not Usable (N, R.Nodes (I - 1), R.Nodes (I)) then
               return False;
            end if;
            Cost := Cost + Edge_Cost (N, R.Nodes (I - 1), R.Nodes (I));
         end if;
      end loop;
      return Cost = R.Cost;
   end Valid_Path;

   procedure Reserve (N : in out Network; S, T : Channel; R : Route;
                      ID : Payload_ID; Data : Payload; Result : out Admission) is
      Free_Slot : Natural := 0;
   begin
      if ID <= N.Last_ID then
         Result := Duplicate_Or_Stale;
         return;
      end if;
      for C of Data loop
         if C not in '0' .. '2' then
            Result := Invalid_Payload;
            return;
         end if;
      end loop;
      if not Valid_Path (N, S, T, R) then
         Result := Invalid_Path;
         return;
      end if;
      for I in Slot loop
         if not N.Slots (I).Active then
            Free_Slot := I;
            exit;
         end if;
      end loop;
      if Free_Slot = 0 then
         Result := Full;
         return;
      end if;
      -- Complete validation before mutation. Simple path means each
      -- directed resource appears at most once. No external effects.
      for I in 2 .. R.Length loop
         declare
            A : constant Channel := R.Nodes (I - 1);
            B : constant Channel := R.Nodes (I);
         begin
            N.Uses (A, B) := P.Acquire (N.Uses (A, B), N.Limit);
         end;
      end loop;
      N.Slots (Free_Slot) := (True, ID, Data, R);
      N.Last_ID := ID;
      Result := Accepted;
   end Reserve;

   procedure Release (N : in out Network; ID : Payload_ID;
                      Released : out Boolean; Data : out Payload) is
   begin
      Released := False;
      Data := (others => '0');
      for I in Slot loop
         if N.Slots (I).Active and then N.Slots (I).ID = ID then
            declare
               R : constant Route := N.Slots (I).Path;
            begin
               for J in 2 .. R.Length loop
                  if N.Uses (R.Nodes (J - 1), R.Nodes (J)) = 0 then
                     raise Program_Error with "reservation capacity debt";
                  end if;
               end loop;
               for J in 2 .. R.Length loop
                  declare
                     A : constant Channel := R.Nodes (J - 1);
                     B : constant Channel := R.Nodes (J);
                  begin
                     N.Uses (A, B) := P.Give_Back (N.Uses (A, B));
                  end;
               end loop;
            end;
            Data := N.Slots (I).Data;
            N.Slots (I) := (others => <>);
            Released := True;
            return;
         end if;
      end loop;
   end Release;

   function Inspect (N : Network) return Coverage is
      R : Coverage := (others => 0);
      type Ledger_Counts is array (Channel, Channel) of Natural;
      Expected : Ledger_Counts := (others => (others => 0));
   begin
      for Item of N.Slots loop
         if Item.Active then
            R.Active := R.Active + 1;
            for J in 2 .. Item.Path.Length loop
               declare
                  A : constant Channel := Item.Path.Nodes (J - 1);
                  B : constant Channel := Item.Path.Nodes (J);
               begin
                  Expected (A, B) := Expected (A, B) + 1;
               end;
            end loop;
         end if;
      end loop;
      for A in Channel loop
         for B in Channel loop
            R.Used := R.Used + N.Uses (A, B);
            if N.Uses (A, B) > Expected (A, B) then
               R.Leakage := R.Leakage + N.Uses (A, B) - Expected (A, B);
            elsif Expected (A, B) > N.Uses (A, B) then
               R.Debt := R.Debt + Expected (A, B) - N.Uses (A, B);
            end if;
            if Edge_Cost (N, A, B) = 0 then
               R.Missing := R.Missing + 1;
            elsif not N.Guards (A, B) or else not Node_Open (N, A)
              or else not Node_Open (N, B)
            then
               R.Guarded := R.Guarded + 1;
            elsif N.Uses (A, B) >= N.Limit then
               R.Saturated := R.Saturated + 1;
            else
               R.Available := R.Available + 1;
            end if;
         end loop;
      end loop;
      R.Last_ID := N.Last_ID;
      return R;
   end Inspect;

   function Usage (N : Network; S, T : Channel) return P.Count is (N.Uses (S, T));
end QEC_Hilbert;
