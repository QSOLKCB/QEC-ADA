-- SPDX-License-Identifier: MPL-2.0
with Qec_Four_State;
package Qec_Lattice_603 is
   subtype Word is Qec_Four_State.Word;
   type Words is array (Positive range <>) of Word;
   type Shape is (S3, S5, S8);
   type Encoding is (GF4_Symbol, Pauli_Label);
   subtype Symmetry is Natural range 0 .. 47;
   function Side (S : Shape) return Positive;
   function Width (K : Encoding) return Positive;
   function Cells (S : Shape) return Positive;
   function Payload_Count (S : Shape; K : Encoding) return Positive;
   function Mask_Count (S : Shape) return Positive;
   function Index_Of (S : Shape; X, Y, Z : Natural) return Natural;
   procedure Validate (S : Shape; K : Encoding; P, M : Words);
   procedure Transform (S : Shape; K : Encoding; T : Symmetry;
                        P, M : Words; Result_P, Result_M : out Words);
   procedure Project (Target : Shape; K : Encoding; P, M : Words;
                      Result_P, Result_M : out Words);
end Qec_Lattice_603;
