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
   type Gate_Kind is (SUM_Gate, SWAP_Gate);
   type Gate is record
      Kind : Gate_Kind := SWAP_Gate;
      A, B : Species_Index := 0;
      DX, DY : Shift := 0;
      W : QEC_Gate_Step.Weight := 1;
   end record;
   type Circuit is array (Positive range <>) of Gate;
   procedure Replay
     (LX, LY : Period; Species : Species_Count;
      Gates : Circuit; Backward : Boolean;
      X, Z : in out QEC_Linear_GF3.Vector);
end QEC_Finite_Circuit;
