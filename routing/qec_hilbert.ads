-- SPDX-License-Identifier: MPL-2.0
with QEC_Hilbert_Primitives;
package QEC_Hilbert is
   package P renames QEC_Hilbert_Primitives;
   subtype Channel is P.Channel;
   subtype Axis is Natural range 0 .. 5;
   type Mask is mod 2 ** 64 with Size => 64;
   subtype Axis_Mask is Natural range 0 .. 63;
   subtype Payload is String (1 .. 64);
   subtype Payload_ID is Natural range 1 .. 1_000_000;
   type Algorithm is (Flat, First_Free, BFS, Dijkstra);
   type Outcome is (Found, Unreachable, Blocked, Greedy_Blocked);
   type Path_Array is array (Positive range 1 .. 64) of Channel;
   type Route is record
      Status : Outcome := Unreachable;
      Length : Natural range 0 .. 64 := 0;
      Nodes : Path_Array := (others => 0);
      Cost : Natural range 0 .. 378 := 0;
      Explored : Natural range 0 .. 64 := 0;
   end record;
   type Network is limited private;
   type Admission is (Accepted, Invalid_Path, Duplicate_Or_Stale, Full, Invalid_Payload);
   type Coverage is record
      Missing, Guarded, Saturated, Available, Used, Active, Last_ID,
      Leakage, Debt : Natural;
   end record;

   function Singleton (I : Channel) return Mask;
   function Back_Mask (M : Mask) return Integer;
   function Prefix (I : Channel; L : P.Level) return Channel;
   function Flip (I : Channel; A : Axis) return Channel;
   procedure Configure (N : in out Network; Axes : Axis_Mask;
                        Enabled : Mask; Limit : P.Capacity);
   procedure Set_Guard (N : in out Network; S, T : Channel; Open : Boolean);
   function Find (N : Network; S, T : Channel; M : Algorithm) return Route;
   function Valid_Path (N : Network; S, T : Channel; R : Route) return Boolean;
   procedure Reserve (N : in out Network; S, T : Channel; R : Route;
                      ID : Payload_ID; Data : Payload; Result : out Admission);
   procedure Release (N : in out Network; ID : Payload_ID;
                      Released : out Boolean; Data : out Payload);
   function Inspect (N : Network) return Coverage;
   function Usage (N : Network; S, T : Channel) return P.Count;
private
   subtype Slot is Positive range 1 .. 16;
   type Edge_Counts is array (Channel, Channel) of P.Count;
   type Edge_Guards is array (Channel, Channel) of Boolean;
   type Reservation is record
      Active : Boolean := False;
      ID : Payload_ID := 1;
      Data : Payload := (others => '0');
      Path : Route;
   end record;
   type Reservations is array (Slot) of Reservation;
   type Network is limited record
      Axes : Axis_Mask := 63;
      Enabled : Mask := Mask'Last;
      Limit : P.Capacity := 2;
      Guards : Edge_Guards := (others => (others => True));
      Uses : Edge_Counts := (others => (others => 0));
      Slots : Reservations := (others => (others => <>));
      Last_ID : Natural range 0 .. Payload_ID'Last := 0;
   end record;
end QEC_Hilbert;
