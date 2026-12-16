--  SPDX-License-Identifier: MPL-2.0
package body QEC_E8 is
   function Coset (X : Observation; Offset : Natural) return Result is
      P       : Point;
      Odd     : Boolean := False;
      Repair  : Axis := Axis'First;
      Change  : Integer := 0;
      Largest : Integer := -1;
      Cost    : Natural := 0;
   begin
      for I in Axis loop
         declare
            R : constant Natural := (X (I) - Offset) mod Scale;
            D : constant Integer := (if R > Scale / 2 then R - Scale else R);
         begin
            P (I) := X (I) - D;
            Odd := Odd xor (((P (I) - Offset) / Scale) mod 2 = 1);
            --  Flip one parity at minimum added cost S^2 - 2 S |D|.
            --  Prefer the earliest decrease, otherwise the latest increase.
            if abs D > Largest or else (abs D = Largest and then Change > 0) then
               Repair := I;
               Change := (if D > 0 then Scale else -Scale);
               Largest := abs D;
            end if;
         end;
      end loop;
      if Odd then
         P (Repair) := P (Repair) + Change;
      end if;
      for I in Axis loop
         Cost := Cost + (X (I) - P (I)) ** 2;
      end loop;
      return (P, Cost);
   end Coset;

   function Nearest (X : Observation) return Result is
      A : constant Result := Coset (X, 0);
      B : constant Result := Coset (X, Scale / 2);
   begin
      if A.Squared < B.Squared or else
        (A.Squared = B.Squared and then A.Location < B.Location)
      then
         return A;
      end if;
      return B;
   end Nearest;
end QEC_E8;
