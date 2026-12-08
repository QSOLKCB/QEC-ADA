-- SPDX-License-Identifier: MPL-2.0
with Interfaces;
with Qec_Four_State;
package Qec_Nexus_503 is
   subtype U32 is Interfaces.Unsigned_32;
   Max_Cells : constant := 64;
   Max_Rounds : constant := 1024;
   type State is array (Natural range <>) of Qec_Four_State.Z4;
   subtype Vertex is Natural range 0 .. 11;
   subtype Edge is Natural range 0 .. 23;
   subtype Face is Natural range 0 .. 7;
   type Point is array (1 .. 3) of Integer range -1 .. 1;
   type Pair is array (1 .. 2) of Vertex;
   type Triangle is array (1 .. 3) of Vertex;
   type Points is array (Vertex) of Point;
   type Pairs is array (Edge) of Pair;
   type Triangles is array (Face) of Triangle;
   type Colours is array (Edge) of Natural range 0 .. 3;
   type Owners is array (Edge) of Face;
   -- Generated from the coordinate contract; independently reconstructed in Python.
   V : constant Points := [[-1, -1, 0], [-1, 0, -1], [-1, 0, 1], [-1, 1, 0], [0, -1, -1], [0, -1, 1], [0, 1, -1], [0, 1, 1], [1, -1, 0], [1, 0, -1], [1, 0, 1], [1, 1, 0]];
   E : constant Pairs := [[0, 1], [0, 2], [0, 4], [0, 5], [1, 3], [1, 4], [1, 6], [2, 3], [2, 5], [2, 7], [3, 6], [3, 7], [4, 8], [4, 9], [5, 8], [5, 10], [6, 9], [6, 11], [7, 10], [7, 11], [8, 9], [8, 10], [9, 11], [10, 11]];
   T : constant Triangles := [[0, 1, 4], [0, 2, 5], [1, 3, 6], [2, 3, 7], [4, 8, 9], [5, 8, 10], [6, 9, 11], [7, 10, 11]];
   Colour : constant Colours := [0, 1, 2, 3, 1, 3, 2, 0, 2, 3, 3, 2, 0, 1, 1, 0, 0, 1, 1, 0, 2, 3, 3, 2];
   Owner : constant Owners := [0, 1, 0, 1, 2, 0, 2, 3, 1, 3, 2, 3, 4, 4, 5, 5, 6, 6, 7, 7, 4, 5, 6, 7];
   function Seeded (Cells : Natural; Seed : U32) return State;
   procedure Step (S : in out State; Seed : U32; Round : Natural;
                   Inverse : Boolean := False);
   -- Direction index 4*family+quadrant, distinct from vertex ordering.
   function Walk (D, Lane, Rounds : Natural; Inverse : Boolean) return Natural;
end Qec_Nexus_503;
