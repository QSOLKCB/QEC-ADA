-- SPDX-License-Identifier: MPL-2.0
import Lean

namespace QADA608

-- Abstract mathematical request, independent of its routing preference.
structure Request where
  model : Nat
  policy : Nat
  syndrome : Nat

structure Routed where
  id : Nat
  tick : Nat
  ttl : Nat
  route : Nat
  request : Request

def propose (r : Routed) : Routed := { r with route := 2 }

theorem proposal_preserves_protected (r : Routed) :
    (propose r).request = r.request ∧
    (propose r).id = r.id ∧ (propose r).tick = r.tick ∧
    (propose r).ttl = r.ttl := by
  exact ⟨rfl, rfl, rfl, rfl⟩

-- The four base-4 digits retain exactly the bounded 8-bit observation.
theorem digit_roundtrip (s : Nat) (h : s < 256) :
    s % 4 + 4 * (s / 4 % 4) + 16 * (s / 16 % 4) +
      64 * (s / 64 % 4) = s := by
  omega

-- Local mathematical parity, conditional on admitted request equality.
theorem route_erasure {Result : Type} (decode : Request → Result) (r : Routed) :
    decode (propose r).request = decode r.request := by
  rfl

end QADA608
