-- SPDX-License-Identifier: MPL-2.0
with QEC_Dixon;
with QEC_Tomo;
package QEC_Codec is
   package D renames QEC_Dixon;
   package T renames QEC_Tomo;
   type Method is (Dense, Sparse, Masked, Adaptive);
   function Encode (X : D.Element; M : Method) return String;
   function Decode (Wire : String; M : Method) return D.Element;
   function Pack_Trits (X : T.Vector) return String;
   function Unpack_Trits (Wire : String) return T.Vector;
   function Pack_Key (K : T.Key) return String;
   function Unpack_Key (Wire : String) return T.Key;
end QEC_Codec;
