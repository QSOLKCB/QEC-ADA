-- SPDX-License-Identifier: MPL-2.0
with Qec_Ququart_Oracle; use Qec_Ququart_Oracle;
package body Qec_Information_506 is
   subtype Class_Id is Natural range 0 .. 4095;
   type Entry_Info is record
      Count : Natural := 0;
      First : Integer := -1;
   end record;
   type Census is array (Domain, Class_Id) of Entry_Info;
   function Parity (P : Pattern) return Natural is
      X : Pattern := P;
      R : Natural := 0;
   begin
      while X /= 0 loop
         R := 1 - R;
         X := X and (X - 1);
      end loop;
      return R;
   end Parity;
   function Class_Of (E : Pattern) return Class_Id is
     (16 * Natural (Measure (E)) +
      Parity (E and 31) + 2 * Parity ((E / 32) and 31) +
      4 * Parity ((E / 1024) and 31) +
      8 * Parity ((E / 32768) and 31));
   function Build return Census is
      R : Census := [others => [others => (0, -1)]];
      type Flags is array (Class_Id) of Boolean;
      Eligible : Flags := [others => False];
      K : Class_Id;
      procedure Add (D : Domain; E : Pattern; K : Class_Id) is
      begin
         if R (D, K).Count = 0 then R (D, K).First := Integer (E); end if;
         R (D, K).Count := R (D, K).Count + 1;
      end Add;
   begin
      for S in Syndrome loop
         declare
            C : constant Decision := Decode (S);
         begin
            if C.Found then Eligible (Class_Of (C.Correction)) := True; end if;
         end;
      end loop;
      for E in Pattern loop
         K := Class_Of (E);
         Add (Unrestricted, E, K);
         if Weight (E) <= 1 then Add (Radius_One, E, K); end if;
         if Eligible (K) then Add (Radius_One_Cosets, E, K); end if;
         if Weight (E xor 31) <= 1 then Add (Shifted_Radius_One, E, K); end if;
         if E = 1026 then Add (Refused_Singleton, E, K); end if;
      end loop;
      return R;
   end Build;
   Data : constant Census := Build;
   function Inspect (D : Domain; Mask, Value : Syndrome) return Summary is
      R : Summary := (0, 0, -1, 0);
      Only_Class : Class_Id := 0;
   begin
      if (Value and not Mask) /= 0 then raise Constraint_Error; end if;
      for K in Class_Id loop
         if (Syndrome (K / 16) and Mask) = Value and then Data (D, K).Count > 0 then
            R.States := R.States + Data (D, K).Count;
            R.Cosets := R.Cosets + 1;
            Only_Class := K;
            if R.Representative < 0 or else Data (D, K).First < R.Representative then
               R.Representative := Data (D, K).First;
            end if;
         end if;
      end loop;
      if R.States = 0 then R.Status := 0;
      elsif R.Cosets /= 1 then R.Status := 1;
      elsif Mask /= Syndrome'Last then R.Status := 2;
      else
         declare
            C : constant Decision := Decode (Value);
         begin
            if not C.Found then R.Status := 3;
            elsif Class_Of (C.Correction) /= Only_Class then R.Status := 4;
            else R.Status := 5;
            end if;
         end;
      end if;
      return R;
   end Inspect;
   function Intersect (D : Domain; M1, V1, M2, V2 : Syndrome) return Summary is
   begin
      if (V1 and not M1) /= 0 or else (V2 and not M2) /= 0 then raise Constraint_Error; end if;
      if ((V1 xor V2) and M1 and M2) /= 0 then return (0, 0, -1, 0); end if;
      return Inspect (D, M1 or M2, V1 or V2);
   end Intersect;
end Qec_Information_506;
