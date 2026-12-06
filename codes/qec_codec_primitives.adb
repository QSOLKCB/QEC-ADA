-- SPDX-License-Identifier: MPL-2.0
package body QEC_Codec_Primitives with SPARK_Mode => On is
   function Bias (V : Coefficient) return Encoded is (Natural (V + 1_000_000));
   function Unbias (V : Encoded) return Coefficient is (Long_Long_Integer (V) - 1_000_000);
   function Sparse_Size (N : Occupancy) return Byte_Count is (4 + 4 * N);
   function Mask_Size (N : Occupancy) return Byte_Count is (12 + 3 * N);
end QEC_Codec_Primitives;
