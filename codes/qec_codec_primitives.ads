-- SPDX-License-Identifier: MPL-2.0
package QEC_Codec_Primitives with SPARK_Mode => On is
   subtype Coefficient is Long_Long_Integer range -1_000_000 .. 1_000_000;
   subtype Encoded is Natural range 0 .. 2_000_000;
   subtype Occupancy is Natural range 0 .. 64;
   subtype Byte_Count is Positive range 4 .. 260;
   function Bias (V : Coefficient) return Encoded
     with Global => null, Post => Long_Long_Integer (Bias'Result) = V + 1_000_000;
   function Unbias (V : Encoded) return Coefficient
     with Global => null, Post => Unbias'Result = Long_Long_Integer (V) - 1_000_000;
   function Dense_Size return Byte_Count is (196);
   function Sparse_Size (N : Occupancy) return Byte_Count
     with Global => null, Post => Sparse_Size'Result = 4 + 4 * N;
   function Mask_Size (N : Occupancy) return Byte_Count
     with Global => null, Post => Mask_Size'Result = 12 + 3 * N;
end QEC_Codec_Primitives;
