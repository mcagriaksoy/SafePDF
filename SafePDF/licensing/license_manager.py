"""
Offline Ed25519 License Manager for SafePDF (Individual Pro & B2B).

Verifies signed license keys and license files 100% offline using an
embedded Ed25519 public key. Zero network calls, zero telemetry.
"""

from __future__ import annotations

import base64
import json
import os
import re
import sys
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

# Embedded Production Ed25519 Public Key (raw 32 bytes, URL-safe base64).
# Private key is stored offline outside this repository; never ship it in the app.
EMBEDDED_PUBLIC_KEY_B64 = "9u4-5M1tocsIL7J7n4IrBw9MRpZLCTNG7wb-umgyQLE="

VALID_TIERS = ("pro_annual", "pro_lifetime", "b2b_team", "b2b_enterprise")
B2B_TIERS = ("b2b_team", "b2b_enterprise")
LIFETIME_TIERS = ("pro_lifetime", "b2b_enterprise")


def _b64url_decode(data: str) -> bytes:
    """Decode URL-safe base64 with optional missing padding."""
    cleaned = data.strip()
    padding = "=" * (-len(cleaned) % 4)
    return base64.urlsafe_b64decode(cleaned + padding)


def _canonical_json(payload: Dict[str, Any]) -> bytes:
    """Serialize payload deterministically for signature verification."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


class LicenseManager:
    """Verifies SafePDF Pro and B2B licenses completely offline."""

    def __init__(self, logger=None, public_key_b64: Optional[str] = None):
        self.logger = logger
        key_b64 = public_key_b64 or EMBEDDED_PUBLIC_KEY_B64
        raw_pub = _b64url_decode(key_b64)
        self._public_key = Ed25519PublicKey.from_public_bytes(raw_pub)

    @staticmethod
    def get_user_config_dir() -> str:
        """Return the primary per-user SafePDF config directory."""
        override = os.environ.get("SAFEPDF_CONFIG_DIR")
        if override:
            return override
        return os.path.join(os.path.expanduser("~"), ".safepdf")

    @classmethod
    def get_license_search_paths(cls) -> List[str]:
        """
        Return ordered candidate license file paths for silent activation.

        Checks:
        1. Per-user directories (~/.safepdf/license.key, %APPDATA%/SafePDF/license.key, ~/.safepdf/*.lic)
        2. System-wide shared directories (C:\\ProgramData\\SafePDF\\license.key or /etc/safepdf/license.key)
        """
        candidates: List[str] = []
        user_dir = cls.get_user_config_dir()
        candidates.append(os.path.join(user_dir, "license.key"))

        if sys.platform == "win32":
            appdata = os.environ.get("APPDATA")
            if appdata:
                candidates.append(os.path.join(appdata, "SafePDF", "license.key"))

        if os.path.isdir(user_dir):
            try:
                for fname in sorted(os.listdir(user_dir)):
                    if fname.lower().endswith(".lic"):
                        candidates.append(os.path.join(user_dir, fname))
            except OSError:
                pass

        # System-wide B2B / IT-deployed shared directory
        if sys.platform == "win32":
            program_data = os.environ.get("PROGRAMDATA", r"C:\ProgramData")
            sys_dir = os.path.join(program_data, "SafePDF")
        else:
            sys_dir = "/etc/safepdf"

        candidates.append(os.path.join(sys_dir, "license.key"))
        if os.path.isdir(sys_dir):
            try:
                for fname in sorted(os.listdir(sys_dir)):
                    if fname.lower().endswith(".lic"):
                        candidates.append(os.path.join(sys_dir, fname))
            except OSError:
                pass

        # Deduplicate while preserving order
        seen = set()
        unique: List[str] = []
        for path in candidates:
            norm = os.path.normpath(path)
            if norm not in seen:
                seen.add(norm)
                unique.append(path)
        return unique

    def verify_license(self, file_or_key: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """
        Verify a license from either a file path or a raw license key string.

        Returns:
            (success, message, normalized_license_data)
        """
        if not file_or_key or not isinstance(file_or_key, str):
            return False, "Empty license input.", None

        stripped = file_or_key.strip()
        if os.path.isfile(stripped):
            return self.verify_file(stripped)
        return self.verify_key_string(stripped)

    def verify_file(self, file_path: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Read and verify a license file (.key or .lic)."""
        if not os.path.exists(file_path):
            return False, "License file not found.", None
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read().strip()
        except OSError as exc:
            return False, f"Failed to read license file: {exc}", None

        return self.verify_key_string(content)

    def verify_key_string(self, content: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Verify a license token (`SPDF-...`) or signed JSON payload string."""
        if not content:
            return False, "Empty license key.", None

        raw = content.strip()

        # Format 1: Signed JSON object {"payload": {...}, "signature": "..."}
        if raw.startswith("{"):
            try:
                obj = json.loads(raw)
                payload = obj.get("payload")
                sig_b64 = obj.get("signature")
                if not isinstance(payload, dict) or not isinstance(sig_b64, str):
                    return False, "Invalid license JSON structure.", None
                payload_bytes = _canonical_json(payload)
                sig_bytes = _b64url_decode(sig_b64)
                return self._verify_signature_and_claims(payload_bytes, sig_bytes, payload)
            except Exception as exc:
                return False, f"Malformed license JSON: {exc}", None

        # Format 2: Compact or grouped token: SPDF-<b64_payload>.<b64_sig>
        # Extract `SPDF-...` even if copied with surrounding email text or single-newline wrapping.
        match = re.search(
            r"SPDF-([A-Za-z0-9_=+\-.]+(?:\r?\n[A-Za-z0-9_=+\-.]+)*)",
            raw,
            re.IGNORECASE,
        )
        if match:
            compact = "".join(match.group(1).split()).rstrip(".,;:\"'")
        else:
            compact = "".join(raw.split())
            if compact.upper().startswith("SPDF-"):
                compact = compact[5:]

        if "." not in compact:
            return False, "Invalid license key format.", None

        parts = compact.split(".", 1)
        if len(parts) != 2 or not parts[0] or not parts[1]:
            return False, "Invalid license token segments.", None

        try:
            payload_bytes = _b64url_decode(parts[0])
            sig_bytes = _b64url_decode(parts[1])
            payload = json.loads(payload_bytes.decode("utf-8"))
            if not isinstance(payload, dict):
                return False, "Invalid license payload.", None
        except Exception as exc:
            return False, f"Invalid license encoding: {exc}", None

        return self._verify_signature_and_claims(payload_bytes, sig_bytes, payload)

    def _verify_signature_and_claims(
        self, payload_bytes: bytes, sig_bytes: bytes, payload: Dict[str, Any]
    ) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Verify Ed25519 signature and validate tier, seats, org_name, and expiry."""
        try:
            self._public_key.verify(sig_bytes, payload_bytes)
        except InvalidSignature:
            return False, "Invalid cryptographic signature.", None
        except Exception as exc:
            return False, f"Signature verification error: {exc}", None

        tier = payload.get("tier") or payload.get("type")
        if tier not in VALID_TIERS:
            return False, f"Unsupported license tier: {tier}", None

        seats = payload.get("seats", 1)
        if not isinstance(seats, int) or seats < 1:
            return False, "Invalid seat count in license.", None

        org_name = payload.get("org_name")
        if tier in B2B_TIERS and not org_name:
            org_name = "Enterprise Team"

        expires_raw = payload.get("expires_at", payload.get("expires"))
        is_lifetime = expires_raw is None
        expiry_date_str: Optional[str] = None

        if expires_raw is not None:
            if not isinstance(expires_raw, str):
                return False, "Invalid expiration date format.", None
            try:
                expiry_dt = datetime.strptime(expires_raw, "%Y-%m-%d")
                expiry_date_str = expires_raw
                if datetime.now().date() > expiry_dt.date():
                    return False, f"License expired on {expires_raw}.", self._normalize(
                        payload, tier, seats, org_name, expiry_date_str, is_lifetime
                    )
            except ValueError:
                return False, f"Invalid expiration date: {expires_raw}", None

        normalized = self._normalize(payload, tier, seats, org_name, expiry_date_str, is_lifetime)
        return True, "License verified successfully.", normalized

    @staticmethod
    def _normalize(
        payload: Dict[str, Any],
        tier: str,
        seats: int,
        org_name: Optional[str],
        expires_at: Optional[str],
        is_lifetime: bool,
    ) -> Dict[str, Any]:
        return {
            "license_id": payload.get("license_id", ""),
            "tier": tier,
            "type": tier,
            "seats": seats,
            "org_name": org_name,
            "issued_at": payload.get("issued_at", ""),
            "expires_at": expires_at,
            "expires": expires_at,
            "is_lifetime": is_lifetime,
            "is_b2b": tier in B2B_TIERS,
        }
