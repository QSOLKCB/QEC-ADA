-- SPDX-License-Identifier: MPL-2.0
with QEC_Tomo_Primitives;
package QEC_Tomo is
   package P renames QEC_Tomo_Primitives;
   subtype Channel is Natural range 0 .. 63;
   subtype Field_Element is Natural range 0 .. 80;
   type Vector is array (Channel) of P.Trit;
   type Method is (Scalar, Positional, Bucket, Combined, Quadratic);
   subtype Key is P.Packed;
   function Field_Multiply (A, B : Field_Element) return Field_Element;
   function Width (M : Method) return Positive;
   function Signature (X : Vector; M : Method) return Key;
   type Fault is record
      I : Channel;
      D : P.Trit;
   end record;
   type Fault_List is array (Positive range <>) of Fault;
   function Sparse (F : Fault_List; M : Method) return Key;
end QEC_Tomo;
