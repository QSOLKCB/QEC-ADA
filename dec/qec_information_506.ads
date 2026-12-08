-- SPDX-License-Identifier: MPL-2.0
with Qec_Ququart_Oracle; use Qec_Ququart_Oracle;
package Qec_Information_506 is
   type Domain is (Unrestricted, Radius_One, Radius_One_Cosets, Shifted_Radius_One, Refused_Singleton);
   type Summary is record
      States, Cosets : Natural;
      Representative : Integer;
      Status : Natural;
   end record;
   -- Observations constrain selected syndrome bits. No true error is supplied.
   -- Status 0 empty, 1 ambiguous, 2 incomplete, 3 baseline refused,
   -- 4 incompatible baseline, 5 conditionally eligible (not a correction).
   function Inspect (D : Domain; Mask, Value : Syndrome) return Summary
     with Pre => (Value and not Mask) = 0;
   function Intersect (D : Domain; M1, V1, M2, V2 : Syndrome) return Summary
     with Pre => (V1 and not M1) = 0 and (V2 and not M2) = 0;
end Qec_Information_506;
