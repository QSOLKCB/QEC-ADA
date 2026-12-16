--  SPDX-License-Identifier: MPL-2.0
package QEC_Shield is
   pragma Pure;
   subtype Wide is Long_Long_Integer;
   subtype Axis is Positive range 1 .. 8;
   type Vector is array (Axis) of Wide;
   Zero : constant Vector := [others => 0];
   subtype Sample is Vector
     with Dynamic_Predicate => (for all K of Sample => K in -16_384 .. 16_384);
   subtype Horizon is Positive range 1 .. 32;
   subtype Limit is Wide range 0 .. 4096;
   type State is private;
   type Status is (Gap, Warm, Hold, Lock);
   type Decision is record
      Mode       : Status := Warm;
      Frequency  : Natural range 0 .. 4 := 0;
      Energy     : Wide := 0;
      Cosine     : Vector := Zero;
      Sine       : Vector := Zero;
      Prediction : Vector := Zero;
      Counter    : Vector := Zero;
      Shield     : Vector := Zero;
      Choice     : Natural range 0 .. 2 := 0;
   end record;
   procedure Clear (History : out State);
   procedure Step (History : in out State; Reading : Sample;
                   Ahead : Horizon; Budget : Limit; Answer : out Decision);
private
   type Window is array (0 .. 31) of Vector;
   type State is record
      Data  : Window := [others => Zero];
      Count : Natural range 0 .. 32 := 0;
   end record;
end QEC_Shield;
