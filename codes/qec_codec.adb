-- SPDX-License-Identifier: MPL-2.0
with QEC_Codec_Primitives;
package body QEC_Codec is
   package P renames QEC_Codec_Primitives;
   use type D.Mask;
   use type D.Element;

   function Select_Method (N : P.Occupancy; M : Method) return Method is
   begin
      if M /= Adaptive then
         return M;
      elsif P.Dense_Size <= P.Sparse_Size (N) and then P.Dense_Size <= P.Mask_Size (N) then
         return Dense;
      elsif P.Sparse_Size (N) <= P.Mask_Size (N) then
         return Sparse;
      else
         return Masked;
      end if;
   end Select_Method;

   function Encode (X : D.Element; M : Method) return String is
      Bits : D.Mask := D.Support (X);
      N : constant P.Occupancy := D.Popcount (Bits);
      Mode : constant Method := Select_Method (N, M);
      Size : constant P.Byte_Count :=
        (case Mode is when Dense => P.Dense_Size, when Sparse => P.Sparse_Size (N),
         when Masked => P.Mask_Size (N), when Adaptive => raise Program_Error);
      Wire : String (1 .. Size);
      Pos : Positive := 1;
      procedure Emit (V : Natural) is
      begin
         Wire (Pos) := Character'Val (V);
         Pos := Pos + 1;
      end Emit;
      procedure Value (V : D.Coefficient) is
         U : constant P.Encoded := P.Bias (V);
      begin
         Emit (U / 65_536);
         Emit ((U / 256) mod 256);
         Emit (U mod 256);
      end Value;
   begin
      Emit (81);
      Emit (1);
      Emit (Method'Pos (Mode));
      Emit (N);
      if Mode = Masked then
         for J in 1 .. 8 loop
            Emit (Natural (Bits mod 256));
            Bits := Bits / 256;
         end loop;
      end if;
      for I in D.Channel loop
         if Mode = Dense or else X (I) /= 0 then
            if Mode = Sparse then
               Emit (I);
            end if;
            Value (X (I));
         end if;
      end loop;
      return Wire;
   end Encode;

   function Decode (Wire : String; M : Method) return D.Element is
      X : D.Element := [others => 0];
      Pos : Natural := Wire'First;
      Count : P.Occupancy;
      Mode : Method;
      Last_Index : Integer := -1;
      Bits : D.Mask := 0;
      function Read_Byte return Natural is
         V : Natural;
      begin
         if Pos > Wire'Last then
            raise Constraint_Error with "truncated codec";
         end if;
         V := Character'Pos (Wire (Pos));
         Pos := Pos + 1;
         return V;
      end Read_Byte;
      function Value return D.Coefficient is
         A : constant Natural := Read_Byte;
         B : constant Natural := Read_Byte;
         C : constant Natural := Read_Byte;
      begin
         return P.Unbias (P.Encoded (65_536 * A + 256 * B + C));
      end Value;
   begin
      if Wire'Length not in 4 .. 260 then
         raise Constraint_Error with "invalid codec size";
      end if;
      if Read_Byte /= 81 or else Read_Byte /= 1 then
         raise Constraint_Error with "codec version";
      end if;
      Mode := Method'Val (Read_Byte);
      Count := Read_Byte;
      if Mode = Adaptive or else Mode /= Select_Method (Count, M) then
         raise Constraint_Error with "noncanonical codec mode";
      end if;
      case Mode is
         when Dense =>
            if Wire'Length /= P.Dense_Size then
               raise Constraint_Error;
            end if;
            for I in D.Channel loop
               X (I) := Value;
            end loop;
         when Sparse =>
            if Wire'Length /= P.Sparse_Size (Count) then
               raise Constraint_Error;
            end if;
            for J in 1 .. Count loop
               declare
                  I : constant D.Channel := Read_Byte;
               begin
                  if I <= Last_Index then
                     raise Constraint_Error with "duplicate or unsorted index";
                  end if;
                  Last_Index := I;
                  X (I) := Value;
                  if X (I) = 0 then
                     raise Constraint_Error with "explicit sparse zero";
                  end if;
               end;
            end loop;
         when Masked =>
            if Wire'Length /= P.Mask_Size (Count) then
               raise Constraint_Error;
            end if;
            for J in 0 .. 7 loop
               Bits := Bits or D.Mask (Read_Byte) * 256 ** J;
            end loop;
            if D.Popcount (Bits) /= Count then
               raise Constraint_Error with "mask count mismatch";
            end if;
            for I in D.Channel loop
               if (Bits and D.Bit (I)) /= 0 then
                  X (I) := Value;
                  if X (I) = 0 then
                     raise Constraint_Error with "explicit mask zero";
                  end if;
               end if;
            end loop;
         when Adaptive => raise Constraint_Error;
      end case;
      if Pos /= Wire'Last + 1 or else D.Popcount (D.Support (X)) /= Count then
         raise Constraint_Error with "noncanonical coefficient count";
      end if;
      return X;
   end Decode;

   function Pack_Trits (X : T.Vector) return String is
      W : String (1 .. 13);
      V, Factor : Natural;
   begin
      for J in W'Range loop
         V := 0;
         Factor := 1;
         for I in (J - 1) * 5 .. Natural'Min (J * 5 - 1, 63) loop
            V := V + X (I) * Factor;
            Factor := Factor * 3;
         end loop;
         W (J) := Character'Val (V);
      end loop;
      return W;
   end Pack_Trits;

   function Unpack_Trits (Wire : String) return T.Vector is
      X : T.Vector;
      V : Natural;
   begin
      if Wire'Length /= 13 then
         raise Constraint_Error;
      end if;
      for J in 1 .. 13 loop
         V := Character'Pos (Wire (Wire'First + J - 1));
         for I in (J - 1) * 5 .. Natural'Min (J * 5 - 1, 63) loop
            X (I) := V mod 3;
            V := V / 3;
         end loop;
         if V /= 0 then
            raise Constraint_Error with "noncanonical packed trits";
         end if;
      end loop;
      return X;
   end Unpack_Trits;

   function Pack_Key (K : T.Key) return String is
     (Character'Val (K / 256) & Character'Val (K mod 256));

   function Unpack_Key (Wire : String) return T.Key is
   begin
      if Wire'Length /= 2 then
         raise Constraint_Error;
      end if;
      return T.Key (256 * Character'Pos (Wire (Wire'First)) +
                    Character'Pos (Wire (Wire'Last)));
   end Unpack_Key;
end QEC_Codec;
