-- SPDX-License-Identifier: MPL-2.0
with QEC_Dixon_Primitives;
package QEC_Dixon is
   package P renames QEC_Dixon_Primitives;
   subtype Channel is P.Channel;
   subtype Coefficient is P.Coefficient;
   type Element is array (Channel) of Coefficient;
   type Mask is mod 2 ** 64 with Size => 64;
   type Signed_Basis is record
      Index : Channel;
      Negative : Boolean;
   end record;
   type Trit_Vector is array (Channel) of P.Trit;
   type Signature is array (P.Check_Index) of P.Trit;
   function Basis (I : Channel) return Element;
   function Basis_Product (I, J : Channel) return Signed_Basis;
   function Multiply (X, Y : Element) return Element;
   function Conjugate (X : Element) return Element;
   function Complex_Conjugate (X : Element) return Element;
   function Rotate (X : Element) return Element;
   function Swap_Halves (X : Element) return Element;
   function Sigma (X : Element) return Element;
   function Project4 (X : Element; Left_Neg, Right_Neg : Boolean) return Element;
   function Bit (I : Channel) return Mask;
   function Support (X : Element) return Mask;
   function Popcount (M : Mask) return Natural;
   function Partner_Mask (M : Mask) return Mask;
   function Syndrome (X : Trit_Vector) return Signature;
   function Bucket_Signature (X : Trit_Vector) return Signature;
   type Moments is record
      Sum, Weighted, Norm2, Trace, Trace2 : Long_Long_Integer;
   end record;
   function Observe (X : Element) return Moments;
end QEC_Dixon;
