-- SPDX-License-Identifier: MPL-2.0
package body QEC_Resilient_Gate with SPARK_Mode => On is
   function May_Publish
     (Exact_Match, Checkpoint_OK, Codec_OK, Temporal_OK, Route_OK,
      Guard_Clear : Boolean) return Boolean is
     (Exact_Match and then Checkpoint_OK and then Codec_OK and then
      Temporal_OK and then Route_OK and then Guard_Clear);
end QEC_Resilient_Gate;
