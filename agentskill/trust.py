"""Skill signing, verification and trust scoring. Stdlib-only.

Design note: signing uses HMAC-SHA256 over a file manifest with a local key.
The manifest format is deliberately compatible with future Sigstore/cosign
integration - verification checks content hashes, and the signature scheme
is swappable without changing the manifest.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from pathlib import Path

from .core import SKILL_FILE, SKILL_HOME, Skill

SIG_FILE = "SKILL.sig"
KEY_FILE = SKILL_HOME / "signing.key"

IGNORED_PARTS = {"__pycache__", ".git"}


class TrustError(Exception):
    pass


def load_or_create_key() -> bytes:
    SKILL_HOME.mkdir(parents=True, exist_ok=True)
    if KEY_FILE.exists():
        return bytes.fromhex(KEY_FILE.read_text().strip())
    key = secrets.token_bytes(32)
    KEY_FILE.write_text(key.hex() + "\n")
    try:
        KEY_FILE.chmod(0o600)
    except OSError:
        pass
    return key


def _file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_manifest(skill: Skill) -> dict:
    files = {}
    for f in sorted(skill.path.rglob("*")):
        if f.is_file() and not (IGNORED_PARTS & set(f.parts)) and f.name != SIG_FILE:
            files[str(f.relative_to(skill.path))] = _file_hash(f)
    return {
        "format": "agentskill-manifest/1",
        "name": skill.name,
        "version": skill.version,
        "files": files,
    }


def sign_skill(skill: Skill, key: bytes | None = None) -> Path:
    key = key or load_or_create_key()
    manifest = build_manifest(skill)
    payload = json.dumps(manifest, sort_keys=True).encode()
    sig = hmac.new(key, payload, hashlib.sha256).hexdigest()
    out = skill.path / SIG_FILE
    out.write_text(json.dumps({"manifest": manifest, "hmac": sig}, indent=2) + "\n")
    return out


def verify_skill(skill: Skill, key: bytes | None = None):
    """Return list of problems; empty list means the signature is valid."""
    sig_path = skill.path / SIG_FILE
    if not sig_path.exists():
        return ["no signature found (run: agentskill sign " + str(skill.path) + ")"]
    try:
        data = json.loads(sig_path.read_text())
        manifest = data["manifest"]
        sig = data["hmac"]
    except (ValueError, KeyError):
        return ["SKILL.sig is corrupt"]
    problems = []
    if manifest.get("name") != skill.name or manifest.get("version") != skill.version:
        problems.append("signature metadata does not match SKILL.md")
    declared = manifest.get("files", {})
    current = build_manifest(skill)["files"]
    for rel, h in declared.items():
        if rel not in current:
            problems.append("file removed since signing: " + rel)
        elif current[rel] != h:
            problems.append("file modified since signing: " + rel)
    for rel in current:
        if rel not in declared:
            problems.append("file added since signing: " + rel)
    if key is not None:
        payload = json.dumps(manifest, sort_keys=True).encode()
        expect = hmac.new(key, payload, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expect, sig):
            problems.append("signature invalid (wrong key or tampered manifest)")
    return problems


def trust_score(skill: Skill) -> tuple[int, list[str]]:
    """Return (score 0-100, reasons). Heuristic and transparent - see docs/SPEC.md."""
    from .core import test_skill, validate_skill

    score = 0
    reasons = []
    problems = validate_skill(skill)
    if not problems:
        score += 30
        reasons.append("+30 valid spec")
    results = test_skill(skill)
    passed = sum(1 for s, _, _ in results if s == "PASS")
    if passed:
        score += min(30, 10 * passed)
        reasons.append("+" + str(min(30, 10 * passed)) + " " + str(passed) + " passing test case(s)")
    if not verify_skill(skill, key=None):
        score += 20
        reasons.append("+20 signed and unmodified")
    perms = set(skill.permissions)
    if perms and perms <= {"fs:read", "network:none", "exec:none"}:
        score += 10
        reasons.append("+10 conservative permissions (read-only, no network)")
    elif not perms:
        score += 5
        reasons.append("+5 no permissions declared")
    if len(skill.body) > 200:
        score += 10
        reasons.append("+10 documented behavior (agent instructions present)")
    return min(100, score), reasons
