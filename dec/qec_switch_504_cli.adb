-- SPDX-License-Identifier: MPL-2.0
-- Bounded classical syndrome transport; not a quantum decoder.
with Ada.Command_Line; use Ada.Command_Line;
with Ada.Text_IO; use Ada.Text_IO;
with Ada.Strings; use Ada.Strings;
with Ada.Strings.Fixed; use Ada.Strings.Fixed;
procedure Qec_Switch_504_Cli is
   Max_Requests : constant := 64;
   subtype Resource is Natural range 0 .. 27;
   type Mask is mod 2 ** 28;
   type Request is record
      Tick, Src, Dst, Kind, Payload, Fault : Natural;
   end record;
   type Request_List is array (Positive range 1 .. Max_Requests) of Request;
   type Allocation is record
      Status, Start, Finish, Route : Integer := -1;
      Links : Mask := 0;
   end record;
   type Allocations is array (Positive range 1 .. Max_Requests) of Allocation;
   type Clock_List is array (Resource) of Natural;
   Requests : Request_List;
   Results : Allocations;
   Busy_Until : Clock_List := [others => 0];
   Mode, Epoch, Count, Capacity, TTL : Natural;
   function Img (N : Integer) return String is (Trim (Integer'Image (N), Both));
   function Read_Number (S : String; Pos : in out Natural;
                         Limit : Natural) return Natural is
      N : Natural := 0;
      Start : constant Natural := Pos;
      Digit : Natural;
   begin
      while Pos <= S'Last and then S (Pos) in '0' .. '9' loop
         Digit := Character'Pos (S (Pos)) - Character'Pos ('0');
         if N > Limit / 10 or else (N = Limit / 10 and then Digit > Limit mod 10) then
            raise Constraint_Error;
         end if;
         N := N * 10 + Digit;
         Pos := Pos + 1;
      end loop;
      if Pos = Start or else (Pos - Start > 1 and then S (Start) = '0') then
         raise Constraint_Error;
      end if;
      if Pos <= S'Last then
         if S (Pos) /= ' ' then raise Constraint_Error; end if;
         Pos := Pos + 1;
         if Pos > S'Last then raise Constraint_Error; end if;
      end if;
      return N;
   end Read_Number;
   function Bounded_Line return String is
      S : String (1 .. 128);
      Last : Natural;
   begin
      Get_Line (S, Last);
      if Last = S'Last then raise Constraint_Error; end if;
      return S (1 .. Last);
   end Bounded_Line;
   function Bit (R : Resource) return Mask is (2 ** R);
   function Path (Q : Request; P : Natural) return Mask is
      M : Mask := Bit (2 * Q.Src + P) or Bit (8 + 4 * P + Q.Dst)
        or Bit (16 + Q.Src) or Bit (20 + Q.Dst);
   begin
      if Mode = 0 or else Mode = 1 or else Mode = 4 or else Mode = 5 then
         M := M or Bit (24 + P);
      end if;
      if Mode = 1 then M := M or Bit (26 + Q.Src mod 2); end if;
      return M;
   end Path;
   function Duration return Natural is
     (case Mode is when 0 => 3, when 1 => 4, when 4 => 1, when others => 2);
   function Free (M : Mask; At_Tick : Natural) return Boolean is
   begin
      for R in Resource loop
         if (M and Bit (R)) /= 0 and then Busy_Until (R) > At_Tick then
            return False;
         end if;
      end loop;
      return True;
   end Free;
   procedure Schedule (I : Positive) is
      Q : constant Request := Requests (I);
      D : constant Natural := Duration;
      Deadline : constant Natural := Q.Tick + TTL;
      Preferred : constant Natural := (if Mode = 1 then Q.Dst / 2
                                         elsif Mode = 3 or else Mode = 4 then Q.Dst mod 2
                                         else 0);
      M : Mask;
      P, Waiting : Natural;
      Eligible : Boolean;
   begin
      Results (I).Status := (if Mode <= 2 and then D <= TTL then 1 else 3);
      for At_Tick in Q.Tick .. Deadline loop
         Eligible := (case Mode is
           when 0 .. 2 => At_Tick = Q.Tick,
           when 3 => At_Tick = Q.Tick or else At_Tick = Q.Tick + 2,
           when 4 => At_Tick mod 4 = Q.Dst,
           when others => True);
         if Eligible and then At_Tick + D <= Deadline then
            for Alternative in 0 .. (if Mode = 4 then 0 else 1) loop
               P := (Preferred + Alternative) mod 2;
               M := Path (Q, P);
               if Free (M, At_Tick) then
                  if Mode = 5 and then At_Tick > Q.Tick then
                     Waiting := 0;
                     for J in 1 .. I - 1 loop
                        if Requests (J).Src = Q.Src and then
                           Results (J).Status = 0 and then
                           Results (J).Start > Integer (Q.Tick)
                        then Waiting := Waiting + 1; end if;
                     end loop;
                     if Waiting >= Capacity then
                        Results (I).Status := 2;
                        return;
                     end if;
                  end if;
                  Results (I) := (0, At_Tick, At_Tick + D, P, M);
                  for R in Resource loop
                     if (M and Bit (R)) /= 0 then Busy_Until (R) := At_Tick + D; end if;
                  end loop;
                  return;
               end if;
            end loop;
         end if;
      end loop;
   end Schedule;
   procedure Wire (I : Positive; Tick, Dst, Payload : Natural) is
      Q : constant Request := Requests (I);
   begin
      Put_Line ("W " & Img (I) & " " & Img (Epoch) & " " & Img (Q.Src) & " " &
                Img (Dst) & " " & Img (Q.Kind) & " " & Img (Tick) & " " & Img (Payload));
   end Wire;
begin
   if Argument_Count /= 0 then raise Constraint_Error; end if;
   declare
      S : constant String := Bounded_Line;
      P : Natural := S'First;
   begin
      Mode := Read_Number (S, P, 5);
      Epoch := Read_Number (S, P, 65_535);
      Count := Read_Number (S, P, Max_Requests);
      Capacity := Read_Number (S, P, 4);
      TTL := Read_Number (S, P, 16);
      if P /= S'Last + 1 or else Count = 0 or else TTL = 0 then raise Constraint_Error; end if;
   end;
   for I in 1 .. Count loop
      declare
         S : constant String := Bounded_Line;
         P : Natural := S'First;
         Q : Request;
      begin
         Q.Tick := Read_Number (S, P, 4_095);
         Q.Src := Read_Number (S, P, 3);
         Q.Dst := Read_Number (S, P, 3);
         Q.Kind := Read_Number (S, P, 1);
         Q.Payload := Read_Number (S, P, 255);
         Q.Fault := Read_Number (S, P, 6);
         if P /= S'Last + 1 or else
            (I > 1 and then Q.Tick < Requests (I - 1).Tick)
         then raise Constraint_Error; end if;
         Requests (I) := Q;
      end;
   end loop;
   if not End_Of_File then raise Constraint_Error; end if;
   for I in 1 .. Count loop Schedule (I); end loop;
   for I in 1 .. Count loop
      declare
         A : constant Allocation := Results (I);
         Q : constant Request := Requests (I);
      begin
         Put_Line ("A " & Img (I) & " " & Img (A.Status) & " " & Img (A.Start) &
                   " " & Img (A.Finish) & " " & Img (A.Route) & " " & Img (Integer (A.Links)));
         if A.Status = 0 and then Q.Fault /= 1 then
            Wire (I, Natural (A.Finish) +
                    (if Q.Fault = 3 then 8 elsif Q.Fault = 5 then TTL + 1 else 0),
                  (if Q.Fault = 6 then (Q.Dst + 1) mod 4 else Q.Dst),
                  (if Q.Fault = 4 then
                    (if Q.Payload mod 2 = 0 then Q.Payload + 1 else Q.Payload - 1)
                   else Q.Payload));
            if Q.Fault = 2 then Wire (I, Natural (A.Finish) + 1, Q.Dst, Q.Payload); end if;
         end if;
      end;
   end loop;
exception
   when others =>
      Put_Line (Standard_Error, "REFUSED: malformed batch or execution failure");
      Set_Exit_Status (Failure);
end Qec_Switch_504_Cli;
