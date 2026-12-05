# SPDX-License-Identifier: MPL-2.0
"""Adversarial tests for local archive handling and configured CI trust."""
from __future__ import annotations

import copy
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import qecada


CHECKOUT = "actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683"
REQUIRED_DONORS = {
    ".donor-qec": ("QSOLKCB/QEC", "27bbc798c4e38138ca5b0fff70b15c3271a1917d"),
    ".donor-qec-bp": ("QSOLKCB/QEC", "27bbc798c4e38138ca5b0fff70b15c3271a1917d"),
    ".donor-nisqec": ("Simula-UiB/nisqec", "913e0f26b07919ab73d7052159196599d34a2969"),
    ".donor-explicit-qldpc": ("lilyxy/Check-weight-constrained-quantum-codes",
                             "0e6c3e281fe044315286fbdcf5295cb16f47f90d"),
}


def checkout_steps(workflow):
    """Audit the repository's block-style workflow convention, not arbitrary YAML.

    Recognize both named steps and '- uses:' steps. Reject unfamiliar
    checkout declarations rather than silently skipping them. This
    dependency-free lint complements owner review, not a YAML sandbox.
    """
    lines = workflow.splitlines()
    steps = []
    recognized = set()
    for i, line in enumerate(lines):
        if not line.startswith("      - "):
            continue
        end = i + 1
        while end < len(lines):
            item = lines[end]
            if item.strip() and not item.lstrip().startswith("#"):
                indent = len(item) - len(item.lstrip())
                if indent <= 6:
                    break
            end += 1
        # Step-level keys are at eight spaces (including the first
        # sequence item after replacing its dash with a space).
        body = [(i, "        " + line[8:])]
        body.extend((j, lines[j]) for j in range(i + 1, end))
        uses = [(j, row[14:].strip()) for j, row in body
                if row.startswith("        uses: ")]
        checkout = [(j, value) for j, value in uses
                    if value.lower().startswith("actions/checkout@")]
        if not checkout:
            continue
        if len(uses) != 1 or checkout[0][1] != CHECKOUT:
            raise ValueError("checkout action must use the reviewed exact SHA")
        recognized.add(checkout[0][0])
        # Only inputs in this step's own block 'with:' mapping count.
        with_keys = [(j, row) for j, row in body
                     if row.startswith("        with:")]
        if len(with_keys) != 1 or with_keys[0][1].strip() != "with:":
            raise ValueError("checkout requires one block with mapping")
        start = with_keys[0][0] + 1
        inputs = {}
        for j in range(start, end):
            row = lines[j]
            if not row.strip() or row.lstrip().startswith("#"):
                continue
            if len(row) - len(row.lstrip()) <= 8:
                break
            match = re.fullmatch(r" {10}([a-zA-Z0-9_-]+):\s*(.*?)\s*", row)
            if match is None:
                # Block scalar content such as sparse-checkout paths is
                # deeper than the input mapping.
                if row.startswith("            "):
                    continue
                raise ValueError("unsupported checkout input syntax")
            key, value = match.groups()
            if key in inputs:
                raise ValueError("duplicate checkout input: " + key)
            inputs[key] = value
        if inputs.get("persist-credentials") != "false":
            raise ValueError("each checkout must disable credential persistence")
        if "repository" in inputs and not re.fullmatch(
                r"[0-9a-f]{40}", inputs.get("ref", "")):
            raise ValueError("external checkout requires exact commit ref")
        steps.append(inputs)
    # Fail closed on unexpected formatting, inline mappings, or quoted
    # checkout declarations; the linter intentionally supports the
    # repository's reviewed block style only.
    for i, line in enumerate(lines):
        if not line.lstrip().startswith("#") and "actions/checkout" in line.lower():
            if i not in recognized:
                raise ValueError("unrecognized checkout declaration")
    if not steps:
        raise ValueError("workflow has no audited checkout")
    return steps


def audit_validation_checkout_policy(workflow):
    steps = checkout_steps(workflow)
    for path, (repo, ref) in REQUIRED_DONORS.items():
        matches = [step for step in steps if step.get("path") == path]
        if len(matches) != 1 or (matches[0].get("repository"),
                                 matches[0].get("ref")) != (repo, ref):
            raise ValueError("required pinned donor missing or altered: " + path)
    bp = next(step for step in steps if step.get("path") == ".donor-qec-bp")
    if "sparse-checkout" not in bp:
        raise ValueError("BP donor sparse checkout missing")
    if not any("repository" not in step and "path" not in step for step in steps):
        raise ValueError("default repository checkout missing")
    return steps


class SecurityTests(unittest.TestCase):
    def test_untrusted_manifest_cannot_redirect_mirror_root(self):
        manifest = qecada.inventory()
        for root in ("../../", "/etc", "docs/reference/qec/../../", "docs/reference"):
            altered = copy.deepcopy(manifest)
            altered["mirror_root"] = root
            with self.subTest(root=root), self.assertRaises(ValueError):
                qecada.reference_path(altered, "README.md")

    def test_paths_are_strictly_canonical(self):
        m = qecada.inventory()
        for name in ("../file", "dir/../file", "/etc/passwd", "foo//bar",
                     "foo/./bar", "foo\\bar", "", "foo\x00bar"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                qecada.reference_path(m, name)

    def test_symlinked_directory_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            real = root / "real"
            real.mkdir()
            (root / "docs" / "reference").mkdir(parents=True)
            (root / "docs" / "reference" / "qec").symlink_to(real, target_is_directory=True)
            with patch.object(qecada, "ROOT", root), self.assertRaises(ValueError):
                qecada.reference_path(qecada.inventory(), "README.md")

    def test_pinned_metadata_and_checksums_are_complete(self):
        m = qecada.inventory()
        qecada.checked_headers(m)
        sums = qecada.digest_table(m)
        self.assertEqual(103, len(sums))
        self.assertEqual({x["path"] for x in m["files"]}, set(sums))
        self.assertEqual(0, qecada.verify(m))

    def test_missing_and_changed_sha256_are_rejected(self):
        m = qecada.inventory()
        sha = qecada.sha_inventory()
        sha["files"][0]["sha256"] = "0" * 64
        with patch.object(qecada, "sha_inventory", return_value=sha):
            self.assertEqual(1, qecada.verify(m))
        sha["files"].pop()
        with patch.object(qecada, "sha_inventory", return_value=sha):
            with self.assertRaises(ValueError):
                qecada.digest_table(m)

    def test_archive_browser_uses_inert_source(self):
        html = (ROOT / "gui/index.html").read_text(encoding="utf-8")
        app = (ROOT / "gui/app.js").read_text(encoding="utf-8")
        self.assertIn("connect-src 'none'", html)
        self.assertIn('src="archived-text.js"', html)
        self.assertIn(r"/\.(html|js)$/i.test(item.path)", app)
        self.assertIn("previewText.textContent = content", app)
        self.assertNotIn("innerHTML", app)
        self.assertNotIn("eval(", app)
        packed = (ROOT / "gui/archived-text.js").read_text(encoding="utf-8")
        header = "window.QEC_ADA_ARCHIVE_TEXT = Object.freeze("
        self.assertIn(header, packed)
        content = packed.split(header, 1)[1].rsplit(");", 1)[0]
        archive = json.loads(content)
        self.assertEqual({
            "labs/acoustic-evidence.html",
            "labs/acoustic-evidence.js",
            "labs/digital/index.html",
            "labs/packet/index.html",
        }, set(archive))
        for path, text in archive.items():
            self.assertEqual(
                (ROOT / "docs/reference/qec" / path).read_text(encoding="utf-8"),
                text,
            )

    def test_ci_pins_checkout_and_prevents_credential_persistence(self):
        workflow = (ROOT / ".github/workflows/validate.yml").read_text(encoding="utf-8")
        audit_validation_checkout_policy(workflow)
        proof = (ROOT / ".github/workflows/proof.yml").read_text(encoding="utf-8")
        checkout_steps(proof)
        self.assertIn("path: .donor-nisqec", workflow)
        self.assertIn("path: .donor-explicit-qldpc", workflow)
        self.assertIn("ref: 913e0f26b07919ab73d7052159196599d34a2969", workflow)
        self.assertIn("ref: 0e6c3e281fe044315286fbdcf5295cb16f47f90d", workflow)
        self.assertIn("path: .donor-qec-bp", workflow)
        self.assertIn("src/qec_qldpc_codes.py", workflow)
        self.assertIn("scripts/verify_donor.py --donor .donor-qec", workflow)
        self.assertIn("timeout-minutes: 20", workflow)
        self.assertIn("ref: 27bbc798c4e38138ca5b0fff70b15c3271a1917d", workflow)


    def test_checkout_policy_accepts_additional_secure_job(self):
        workflow = (ROOT / ".github/workflows/validate.yml").read_text(encoding="utf-8")
        extra = (
            "\n  future-secure-job:\n"
            "    runs-on: ubuntu-24.04\n"
            "    steps:\n"
            f"      - uses: {CHECKOUT}\n"
            "        with:\n"
            "          persist-credentials: false\n"
        )
        before = audit_validation_checkout_policy(workflow)
        after = audit_validation_checkout_policy(workflow + extra)
        self.assertEqual(len(before) + 1, len(after))

    def test_checkout_policy_rejects_insecure_additions(self):
        workflow = (ROOT / ".github/workflows/validate.yml").read_text(encoding="utf-8")
        extra = (
            "\n  future-job:\n"
            "    runs-on: ubuntu-24.04\n"
            "    steps:\n"
            f"      - uses: {CHECKOUT}\n"
            "        with:\n"
            "          persist-credentials: false\n"
        )
        for mutation in (
            extra.replace(CHECKOUT, "actions/checkout@v4"),
            extra.replace("persist-credentials: false", "persist-credentials: true"),
            extra.replace("          persist-credentials: false\n", ""),
            extra + "          persist-credentials: true\n",
            extra.replace("          persist-credentials: false\n",
                          f"      - uses: {CHECKOUT}\n"
                          "        with:\n"
                          "          persist-credentials: false\n"),
        ):
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                audit_validation_checkout_policy(workflow + mutation)

    def test_checkout_policy_binds_donor_pin_to_its_own_step(self):
        workflow = (ROOT / ".github/workflows/validate.yml").read_text(encoding="utf-8")
        # A valid ref elsewhere cannot rescue a changed donor checkout.
        simula = REQUIRED_DONORS[".donor-nisqec"][1]
        explicit = REQUIRED_DONORS[".donor-explicit-qldpc"][1]
        swapped = workflow.replace(simula, "temporary-ref").replace(
            explicit, simula).replace("temporary-ref", explicit)
        with self.assertRaises(ValueError):
            audit_validation_checkout_policy(swapped)


if __name__ == "__main__":
    unittest.main()
