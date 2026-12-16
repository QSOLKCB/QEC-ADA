--  SPDX-License-Identifier: MPL-2.0
package QEC_E8 is
   pragma Pure;
   Scale : constant := 4096;
   Limit : constant := 1_000_000_000;
   subtype Axis is Positive range 1 .. 8;
   subtype Tick is Integer range -Limit .. Limit;
   type Observation is array (Axis) of Tick;
   subtype Coordinate is Integer range -Limit - Scale .. Limit + Scale;
   type Point is array (Axis) of Coordinate;
   type Result is record
      Location : Point;
      Squared  : Natural range 0 .. 8 * Scale ** 2;
   end record;

   --  Ties select the lexicographically first point in tick coordinates.
   function Nearest (X : Observation) return Result;
end QEC_E8;
