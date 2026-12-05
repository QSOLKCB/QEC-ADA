# SPDX-License-Identifier: MPL-2.0
"""Real ephemeral signatures and actual local transactional admission."""
from dataclasses import replace
import itertools
import json
import multiprocessing
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qada105_trust as trust

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
except ImportError:
    Ed25519PrivateKey = None


def identity(label):
    return trust.digest(label.encode("ascii"))


def signed_case(operation="operation", result=b"result", signer=None, issuer=None):
    signer = signer or Ed25519PrivateKey.generate()
    issuer = issuer or Ed25519PrivateKey.generate()
    source, inputs = b"source", b"input"
    a = trust.Authority(
        identity(operation), identity("client"), trust.digest(source),
        trust.digest(inputs), trust.digest(result), identity("policy"),
        signer.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw),
        issuer.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw),
        "0"*64)
    evidence = trust.evidence_body(a.context())
    grant = trust.grant_body(a.context(), trust.digest(trust.canonical(evidence)))
    a = replace(a, capability=trust.digest(trust.canonical(grant)))
    raw = trust.canonical({
        "evidence": evidence, "grant": grant,
        "evidence_signature": signer.sign(trust.canonical(evidence)).hex(),
        "grant_signature": issuer.sign(trust.canonical(grant)).hex()})
    return a, raw, source, inputs, result


def admission_worker(path, lid, case, approval, queue):
    a, raw, source, inputs, result = case
    queue.put(trust.admit(path, lid, a, a.client, raw, source, inputs, result,
                          operator_signature=approval)["reason"])


def crash_before_commit(path):
    # SQLite recovery negative control, not a production fault-injection hook.
    db = trust.connect(path)
    db.execute("BEGIN IMMEDIATE")
    db.execute("INSERT INTO events VALUES (1, ?, ?)", (b"uncommitted", "bad"))
    os._exit(17)


def crash_after_commit(path, lid, case, approval):
    a, raw, source, inputs, result = case
    answer = trust.admit(path, lid, a, a.client, raw, source, inputs, result,
                         operator_signature=approval)
    os._exit(18 if answer["reason"] == "ALLOW" else 19)


@unittest.skipUnless(trust.BINARY.is_file(), "native trust kernel not built")
class NativeDecisionTests(unittest.TestCase):
    def test_boolean_domain_and_capacity_boundaries(self):
        for used in (0, 1, 255, 256):
            for flags in itertools.product((False, True), repeat=8):
                reason, append, count = trust.native_decision(used, flags)
                self.assertEqual(trust.decision_oracle(used, flags), reason)
                self.assertEqual(reason == "ALLOW", append)
                self.assertEqual(used + int(append), count)
            for authorized, already in itertools.product((False, True), repeat=2):
                reason, append, count = trust.native_revocation(used, authorized, already)
                self.assertEqual(trust.revocation_oracle(used, authorized, already), reason)
                self.assertEqual(reason == "REVOCATION_ACCEPTED", append)
                self.assertEqual(used + int(append), count)


@unittest.skipUnless(Ed25519PrivateKey is not None and trust.BINARY.is_file(),
                     "optional Ed25519 backend or native kernel unavailable")
class TrustTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "ledger.sqlite"
        self.lid = identity("ledger")
        self.operator = Ed25519PrivateKey.generate()
        self.operator_key = self.operator.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        trust.initialize(self.path, self.lid, self.operator_key)
        self.case = signed_case()
        self.approval = self.approve(self.case[0])

    def approve(self, authority, lid=None):
        return self.operator.sign(trust.canonical(
            trust.operator_body(lid or self.lid, authority))).hex()

    def revoke(self, path, subject, value):
        signature = self.operator.sign(trust.canonical(
            trust.revocation_body(self.lid, subject, value))).hex()
        return trust.revoke(path, self.lid, subject, value, operator_signature=signature)

    def admit(self, case=None, client=None, raw=None, approval=None):
        a, envelope, source, inputs, result = case or self.case
        return trust.admit(self.path, self.lid, a, a.client if client is None else client,
                           envelope if raw is None else raw, source, inputs, result,
                           operator_signature=self.approval if approval is None else approval)

    def test_valid_then_replay_and_alternate_valid_bundle(self):
        first = self.admit()
        self.assertEqual("ALLOW", first["reason"])
        self.assertEqual(trust.NOTICE, first["notice"])
        for case in (self.case, signed_case(result=b"alternate signed result")):
            denied = self.admit(case, approval=self.approve(case[0]))
            self.assertEqual("REPLAYED_OPERATION", denied["reason"])
            self.assertIsNone(denied["notice"])
        self.assertEqual([self.case[0].operation], trust.audit(self.path, self.lid)["spent"])

    def test_independently_signed_transplant_and_wrong_client(self):
        foreign = signed_case("foreign")
        for raw in (foreign[1], trust.canonical({
                **json.loads(self.case[1]), "grant": json.loads(foreign[1])["grant"],
                "grant_signature": json.loads(foreign[1])["grant_signature"]})):
            self.assertEqual("COMPOSITION_DENIED", self.admit(raw=raw)["reason"])
        self.assertEqual("WRONG_CLIENT", self.admit(client=identity("other"))["reason"])
        self.assertEqual("ALLOW", self.admit()["reason"])

    def test_forged_flag_signature_and_artifact_binding(self):
        original = json.loads(self.case[1])
        for changed in ({**original, "verified": True},
                        {**original, "evidence_signature": "0"*128},
                        {**original, "grant_signature": "0"*128}):
            self.assertEqual("COMPOSITION_DENIED", self.admit(raw=trust.canonical(changed))["reason"])
        a, raw, source, inputs, result = self.case
        for index in (2, 3, 4):
            changed = list(self.case)
            changed[index] += b"modified"
            self.assertEqual("COMPOSITION_DENIED", self.admit(tuple(changed))["reason"])
        self.assertEqual("COMPOSITION_DENIED",
                         self.admit((replace(a, policy=identity("other policy")), raw,
                                     source, inputs, result),
                                    approval=self.approve(replace(a, policy=identity("other policy"))))["reason"])
        self.assertEqual("ALLOW", self.admit()["reason"])

    def test_revocation_all_four_subjects_persist(self):
        for subject in trust.KINDS:
            with self.subTest(subject=subject):
                path = Path(self.temp.name) / (subject + ".sqlite")
                trust.initialize(path, self.lid, self.operator_key)
                a, raw, source, inputs, result = self.case
                value = a.identities()[subject]
                self.revoke(path, subject, value)
                self.assertIsNone(self.revoke(path, subject, value))
                got = trust.admit(path, self.lid, a, a.client, raw, source, inputs, result,
                                  operator_signature=self.approval)
                self.assertEqual("REVOKED_" + subject.upper(), got["reason"])
                self.assertIsNone(got["notice"])
                self.assertEqual([value], trust.audit(path, self.lid)["revoked"][subject])

    def test_saturation_never_evicts(self):
        # Fill by trusted revocation events; no expensive signature-loop setup.
        for i in range(trust.CAPACITY):
            self.revoke(self.path, "operation", identity(str(i)))
        before = trust.audit(self.path, self.lid)
        denied = self.admit()
        self.assertEqual("LEDGER_FULL", denied["reason"])
        self.assertIsNone(denied["notice"])
        self.assertIsNone(denied["receipt"])
        with self.assertRaises(ValueError):
            self.revoke(self.path, "policy", identity("later"))
        self.assertEqual(before, trust.audit(self.path, self.lid))

    def test_tampering_wrong_identity_and_no_implicit_creation(self):
        self.admit()
        with self.assertRaises(ValueError):
            trust.audit(self.path, identity("wrong ledger"))
        with self.assertRaises(FileExistsError):
            trust.initialize(self.path, self.lid, self.operator_key)
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE events SET payload=? WHERE seq=1", (b"modified",))
        with self.assertRaises(ValueError):
            self.admit()
        missing = Path(self.temp.name) / "missing.sqlite"
        with self.assertRaises(ValueError):
            trust.audit(missing, self.lid)
        self.assertFalse(missing.exists())

    def test_self_signed_authority_and_cross_ledger_approval_denied(self):
        attacker = Ed25519PrivateKey.generate()
        foreign = signed_case("attacker")
        signature = attacker.sign(trust.canonical(
            trust.operator_body(self.lid, foreign[0]))).hex()
        for case, approval in ((foreign, signature), (foreign, self.approval),
                               (self.case, self.approve(self.case[0], identity("elsewhere")))):
            denied = self.admit(case, approval=approval)
            self.assertEqual("UNAUTHORIZED_OPERATOR", denied["reason"])
            self.assertIsNone(denied["receipt"])
            self.assertIsNone(denied["notice"])
        self.assertEqual(0, trust.audit(self.path, self.lid)["events"])
        self.assertEqual("ALLOW", self.admit()["reason"])

    def test_revocation_requires_bound_operator_signature(self):
        value = self.case[0].operation
        other = Ed25519PrivateKey.generate()
        body = trust.revocation_body(self.lid, "operation", value)
        for signature in (other.sign(trust.canonical(body)).hex(), self.approval,
                          self.operator.sign(trust.canonical(
                              trust.revocation_body(self.lid, "policy", value))).hex()):
            with self.assertRaises(PermissionError):
                trust.revoke(self.path, self.lid, "operation", value,
                             operator_signature=signature)
        self.assertEqual(0, trust.audit(self.path, self.lid)["events"])
        self.revoke(self.path, "operation", value)
        self.assertEqual("REVOKED_OPERATION", self.admit()["reason"])
        self.assertEqual(1, trust.audit(self.path, self.lid)["events"])

    def test_denial_flood_does_not_consume_capacity(self):
        before = trust.audit(self.path, self.lid)
        for _ in range(trust.CAPACITY + 1):
            denied = self.admit(raw=b"invalid")
            self.assertEqual("COMPOSITION_DENIED", denied["reason"])
            self.assertIsNone(denied["receipt"])
            self.assertIsNone(denied["notice"])
        self.assertEqual(before, trust.audit(self.path, self.lid))
        self.assertEqual("ALLOW", self.admit()["reason"])
        self.assertEqual(1, trust.audit(self.path, self.lid)["events"])

    def test_concurrent_processes_single_admission(self):
        ctx = multiprocessing.get_context("spawn")
        queue = ctx.Queue()
        workers = [ctx.Process(target=admission_worker,
                               args=(self.path, self.lid, self.case, self.approval, queue)) for _ in range(4)]
        try:
            for p in workers:
                p.start()
            for p in workers:
                p.join(30)
                self.assertEqual(0, p.exitcode)
            self.assertEqual(["ALLOW"] + ["REPLAYED_OPERATION"]*3,
                             sorted(queue.get(timeout=5) for _ in workers))
            self.assertEqual(1, trust.audit(self.path, self.lid)["events"])
        finally:
            for p in workers:
                if p.is_alive():
                    p.terminate()
                    p.join()
            queue.close()
            queue.join_thread()

    def test_process_crash_before_and_after_commit(self):
        ctx = multiprocessing.get_context("spawn")
        for target, args, exitcode in (
                (crash_before_commit, (self.path,), 17),
                (crash_after_commit, (self.path, self.lid, self.case, self.approval), 18)):
            p = ctx.Process(target=target, args=args)
            p.start()
            p.join(30)
            if p.is_alive():
                p.terminate()
                p.join()
                self.fail("crash probe timed out")
            self.assertEqual(exitcode, p.exitcode)
            if exitcode == 17:
                self.assertEqual(0, trust.audit(self.path, self.lid)["events"])
        self.assertEqual("REPLAYED_OPERATION", self.admit()["reason"])


if __name__ == "__main__":
    unittest.main()
