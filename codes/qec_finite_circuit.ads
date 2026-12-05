-- SPDX-License-Identifier: MPL-2.0
with QEC_Linear_GF3;
with QEC_Gate_Step;
package QEC_Finite_Circuit is
   Max_Period : constant := 4;
   Max_Species : constant := 6;
   Max_Gates : constant := 64;
   subtype Period is Positive range 1 .. Max_Period;
   subtype Species_Count is Positive range 1 .. Max_Species;
   subtype Species_Index is Natural range 0 .. Max_Species - 1;
   subtype Shift is Integer range -Max_Period .. Max_Period;
   -- Private representation: a default slot is explicitly uninitialized,
   -- never an implicit SWAP. Construct usable gates via these functions.
   type Gate is private;
   function Make_SUM
     (Control, Target : Species_Index; DX, DY : Shift;
      W : QEC_Gate_Step.Weight) return Gate;
   function Make_SWAP (Left, Right : Species_Index) return Gate;
   type Circuit is array (Positive range <>) of Gate;
   procedure Replay
     (LX, LY : Period; Species : Species_Count;
      Gates : Circuit; Backward : Boolean;
      X, Z : in out QEC_Linear_GF3.Vector);
private
   type Gate_Kind is (Uninitialized, SUM_Gate, SWAP_Gate);
   type Gate is record
      Kind : Gate_Kind := Uninitialized;
      A, B : Species_Index := 0;
      DX, DY : Shift := 0;
      W : QEC_Gate_Step.Weight := 1;
   end record;
end QEC_Finite_Circuit;
