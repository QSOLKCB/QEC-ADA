-- SPDX-License-Identifier: MPL-2.0
with QEC_Dixon;
with QEC_Hilbert;
package QEC_Zero_Router is
   package D renames QEC_Dixon;
   package H renames QEC_Hilbert;
   subtype Label is Natural range 0 .. 63;
   type Family is array (Label) of D.Element;
   type Relation is array (Label, Label) of Boolean;
   type Inventory is record
      Elements : Family;
      Zero, Disjoint : Relation;
   end record;
   function Prepare return Inventory;
   type Policy is (First_Free, Shortest, Load_Balance, Mask_Only, Annihilation);
   subtype Job_Index is Natural range 0 .. 7;
   subtype Resource is Natural range 0 .. 3;
   subtype Duration is Positive range 1 .. 4;
   type Job is record
      Source, Target : H.Channel;
      Kind : Label;
      Bank : Resource;
      Service : Duration;
      Data : H.Payload;
   end record;
   type Jobs is array (Job_Index) of Job;
   type Job_Result is record
      Start_Tick, End_Tick : Natural := 0;
      Path : H.Route;
   end record;
   type Results is array (Job_Index) of Job_Result;
   type Summary is record
      Searches, Explored, Blocked_Proposals, Peak_Active, Peak_Use,
      Final_Use, Leakage, Debt : Natural := 0;
   end record;
   procedure Schedule (Input : Jobs; Batch : Natural; Mode : Policy;
                       Inv : Inventory; Output : out Results; Stats : out Summary);
end QEC_Zero_Router;
