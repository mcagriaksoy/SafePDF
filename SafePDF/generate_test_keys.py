#!/usr/bin/env python3
"""
Test License Key Generator for SafePDF (Development / QA Only).

Generates Ed25519-signed `SPDF-...` keys and `.key` files for:
- pro_annual
- pro_lifetime
- b2b_team
- b2b_enterprise

WARNING: This script contains the *development* private key matching the
public key in `SafePDF/licensing/license_manager.py`. Replace both keys
with your production keypair stored securely offline before release.
"""

from __future__ import annotations

import argparse
import base64
import json
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Optional

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

# Development Ed25519 Private Key (matches EMBEDDED_PUBLIC_KEY_B64 in license_manager.py)
DEV_PRIVATE_KEY_B64 = "rfZs2biCxTCraS_X4EO_9wxa-RIyXZ8sVFxtArimhlQ="


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii")


def _load_private_key(priv_b64: str = DEV_PRIVATE_KEY_B64) -> Ed25519PrivateKey:
    padding = "=" * (-len(priv_b64) % 4)
    raw = base64.urlsafe_b64decode(priv_b64 + padding)
    return Ed25519PrivateKey.from_private_bytes(raw)


def generate_license_key(
    tier: str = "pro_lifetime",
    seats: int = 1,
    org_name: Optional[str] = None,
    days_valid: Optional[int] = 365,
    priv_b64: str = DEV_PRIVATE_KEY_B64,
) -> str:
    """Create a signed `SPDF-<payload>.<signature>` license key."""
    today = datetime.now().date()
    if tier in ("pro_lifetime", "b2b_enterprise") or days_valid is None:
        expires_at = None
    else:
        expires_at = (today + timedelta(days=days_valid)).strftime("%Y-%m-%d")

    payload: Dict[str, Any] = {
        "license_id": str(uuid.uuid4()),
        "tier": tier,
        "seats": seats,
        "org_name": org_name,
        "issued_at": today.strftime("%Y-%m-%d"),
        "expires_at": expires_at,
    }
    payload_bytes = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    priv_key = _load_private_key(priv_b64)
    sig_bytes = priv_key.sign(payload_bytes)
    return f"SPDF-{_b64url_encode(payload_bytes)}.{_b64url_encode(sig_bytes)}"


def main():
    parser = argparse.ArgumentParser(description="Generate SafePDF test license keys")
    parser.add_argument(
        "--tier",
        choices=["pro_annual", "pro_lifetime", "b2b_team", "b2b_enterprise"],
        help="Generate a single key for this tier (omit to print sample Pro Lifetime + B2B Team keys).",
    )
    parser.add_argument("--seats", type=int, default=1, help="Number of seats (default: 1)")
    parser.add_argument("--org", type=str, default=None, help="Organization name for B2B licenses")
    parser.add_argument("--days", type=int, default=365, help="Validity days for expiring tiers")
    parser.add_argument("--out", type=str, default=None, help="Optional output file path (e.g. license.key)")
    args = parser.parse_args()

    if args.tier:
        key = generate_license_key(
            tier=args.tier,
            seats=args.seats,
            org_name=args.org,
            days_valid=args.days,
        )
        print(f"Tier: {args.tier}\nKey:\n{key}\n")
        if args.out:
            Path(args.out).write_text(key, encoding="utf-8")
            print(f"Saved to {args.out}")
        return

    # Default: generate both pro_lifetime and b2b_team test keys
    lifetime_key = generate_license_key(tier="pro_lifetime", seats=1)
    b2b_key = generate_license_key(tier="b2b_team", seats=10, org_name="Acme Law LLP", days_valid=365)

    print("=== SafePDF Test License Keys ===\n")
    print("[1] pro_lifetime (1 seat, never expires):")
    print(lifetime_key)
    print("\n[2] b2b_team (10 seats, Acme Law LLP, 365 days):")
    print(b2b_key)
    print("\nCLI Activation Example:")
    print(f'  python -m SafePDF.safe_pdf_app --activate-key "{b2b_key}"')


if __name__ == "__main__":
    main()
