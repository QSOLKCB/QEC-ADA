-- SPDX-License-Identifier: MPL-2.0
with QEC_Zero_Router_Gate;
package body QEC_Zero_Router is
   use type D.Element;
   use type D.Mask;
   use type H.Outcome;
   use type H.Admission;
   Zero_Element : constant D.Element := [others => 0];

   function Prepare return Inventory is
      R : Inventory;
      N : Natural := 0;
      X : D.Element;
      B : D.Signed_Basis;
   begin
      for I in D.Channel range 1 .. 63 loop
         B := D.Basis_Product (I, I);
         if B.Index = 0 and then not B.Negative then
            for Negative in Boolean loop
               X := D.Basis (0);
               X (I) := (if Negative then -1 else 1);
               R.Elements (N) := X;
               N := N + 1;
            end loop;
         end if;
      end loop;
      if N /= 62 then
         raise Program_Error with "unexpected binomial family size";
      end if;
      X := D.Basis (2);
      X (11) := -1;
      R.Elements (62) := X;
      R.Elements (63) := D.Basis (4);
      for I in Label loop
         for J in Label loop
            R.Zero (I, J) := D.Multiply (R.Elements (I), R.Elements (J)) = Zero_Element;
            R.Disjoint (I, J) := (D.Support (R.Elements (I)) and
                                  D.Support (R.Elements (J))) = 0;
         end loop;
      end loop;
      return R;
   end Prepare;

   procedure Schedule (Input : Jobs; Batch : Natural; Mode : Policy;
                       Inv : Inventory; Output : out Results; Stats : out Summary) is
      N : H.Network;
      type Status is (Waiting, Running, Done);
      type Status_Array is array (Job_Index) of Status;
      State : Status_Array := [others => Waiting];
      type IDs is array (Job_Index) of H.Payload_ID;
      Ident : IDs := [others => 1];
      Active, Completed : Natural := 0;
      Next_ID : H.Payload_ID := 1;
      Tick : Natural := 0;
      type Score is array (1 .. 3) of Natural;
      function Less (A, B : Score) return Boolean is
      begin
         for K in A'Range loop
            if A (K) /= B (K) then
               return A (K) < B (K);
            end if;
         end loop;
         return False;
      end Less;
      function Resource_Free (I : Job_Index) return Boolean is
      begin
         for J in Job_Index loop
            if State (J) = Running and then Input (I).Bank = Input (J).Bank then
               return False;
            end if;
         end loop;
         return True;
      end Resource_Free;
      function Rank (I : Job_Index; R : H.Route) return Score is
         Load, Penalty : Natural := 0;
      begin
         if Mode = First_Free then
            return [0, 0, 0];
         elsif Mode = Shortest then
            return [0, 0, R.Cost];
         end if;
         for K in 2 .. R.Length loop
            Load := Load + H.Usage (N, R.Nodes (K - 1), R.Nodes (K));
         end loop;
         for J in Job_Index loop
            if State (J) = Running then
               if Mode = Mask_Only and then
                 not Inv.Disjoint (Input (I).Kind, Input (J).Kind)
               then
                  Penalty := Penalty + 1;
               elsif Mode = Annihilation then
                  if not Inv.Zero (Input (I).Kind, Input (J).Kind) then
                     Penalty := Penalty + 1;
                  end if;
                  if not Inv.Zero (Input (J).Kind, Input (I).Kind) then
                     Penalty := Penalty + 1;
                  end if;
               end if;
            end if;
         end loop;
         return [Penalty, Load, R.Cost];
      end Rank;
      function Find_Route (I : Job_Index) return H.Route is
         R : H.Route;
      begin
         R := H.Find (N, Input (I).Source, Input (I).Target,
                      (if Mode = First_Free then H.First_Free else H.Dijkstra));
         Stats.Searches := Stats.Searches + 1;
         Stats.Explored := Stats.Explored + R.Explored;
         if Mode = First_Free and then R.Status /= H.Found then
            Stats.Blocked_Proposals := Stats.Blocked_Proposals + 1;
            R := H.Find (N, Input (I).Source, Input (I).Target, H.Dijkstra);
            Stats.Searches := Stats.Searches + 1;
            Stats.Explored := Stats.Explored + R.Explored;
         end if;
         if R.Status /= H.Found then
            Stats.Blocked_Proposals := Stats.Blocked_Proposals + 1;
         end if;
         return R;
      end Find_Route;
   begin
      Output := [others => <>];
      Stats := (others => 0);
      H.Configure (N, 63, H.Mask'Last, 2);
      if Batch mod 3 = 0 then
         H.Set_Guard (N, 0, 1, False);
         H.Set_Guard (N, 2, 3, False);
      end if;
      while Completed < 8 loop
         for I in Job_Index loop
            if State (I) = Running and then Output (I).End_Tick = Tick then
               declare
                  Released : Boolean;
                  Data : H.Payload;
               begin
                  H.Release (N, Ident (I), Released, Data);
                  if not Released or else Data /= Input (I).Data then
                     raise Program_Error with "payload release mismatch";
                  end if;
                  State (I) := Done;
                  Active := Active - 1;
                  Completed := Completed + 1;
               end;
            end if;
         end loop;
         while Active < 4 loop
            declare
               Found : Boolean := False;
               Best : Score := [others => Natural'Last];
               Selected : Job_Index := 0;
               Path : H.Route;
            begin
               for I in Job_Index loop
                  if State (I) = Waiting and then Resource_Free (I) then
                     declare
                        R : constant H.Route := Find_Route (I);
                     begin
                        if QEC_Zero_Router_Gate.Eligible
                          (Resource_Free (I), Active < 4,
                           H.Valid_Path (N, Input (I).Source, Input (I).Target, R))
                        then
                           declare
                              S : constant Score := Rank (I, R);
                           begin
                              if not Found or else Less (S, Best) then
                                 Found := True;
                                 Best := S;
                                 Selected := I;
                                 Path := R;
                              end if;
                           end;
                        end if;
                     end;
                  end if;
               end loop;
               exit when not Found;
               -- A second independent resource/path check, immediately
               -- before calling the existing native reservation API.
               if not QEC_Zero_Router_Gate.Eligible
                 (Resource_Free (Selected), Active < 4,
                  H.Valid_Path (N, Input (Selected).Source, Input (Selected).Target, Path))
               then
                  raise Program_Error with "ineligible selection";
               end if;
               declare
                  Admit : H.Admission;
               begin
                  H.Reserve (N, Input (Selected).Source, Input (Selected).Target,
                             Path, Next_ID, Input (Selected).Data, Admit);
                  if Admit /= H.Accepted then
                     raise Program_Error with "reservation rejected after validation";
                  end if;
               end;
               Ident (Selected) := Next_ID;
               Next_ID := Next_ID + 1;
               State (Selected) := Running;
               Output (Selected) := (Tick, Tick + Input (Selected).Service, Path);
               Active := Active + 1;
               Stats.Peak_Active := Natural'Max (Stats.Peak_Active, Active);
               for K in 2 .. Path.Length loop
                  Stats.Peak_Use := Natural'Max (Stats.Peak_Use,
                    H.Usage (N, Path.Nodes (K - 1), Path.Nodes (K)));
               end loop;
            end;
         end loop;
         declare
            C : constant H.Coverage := H.Inspect (N);
         begin
            if C.Active /= Active or else C.Leakage /= 0 or else C.Debt /= 0 then
               raise Program_Error with "reservation accounting mismatch";
            end if;
            Stats.Final_Use := C.Used;
            Stats.Leakage := C.Leakage;
            Stats.Debt := C.Debt;
         end;
         exit when Completed = 8;
         if Active = 0 or else Tick >= 32 then
            raise Program_Error with "bounded schedule did not complete";
         end if;
         Tick := Tick + 1;
      end loop;
   end Schedule;
end QEC_Zero_Router;
