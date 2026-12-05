"""Probe every learning-resource URL and stamp is_verified / verified_on.

    python -m app.scripts.verify_resources            # check and update the database
    python -m app.scripts.verify_resources --dry-run  # report only

A resource is marked verified only if the URL answers with HTTP 2xx/3xx (HEAD, falling back to GET).
Failures are left unverified (never deleted) and listed so an admin can review them. Needs internet access.
"""
import argparse
import sys
from datetime import date

import httpx
from sqlalchemy import select

from app.database.session import SessionLocal
from app.models import LearningResource

HEADERS = {"User-Agent": "SkillBridgeLinkCheck/1.0"}


def probe(client: httpx.Client, url: str) -> tuple[bool, str]:
    try:
        r = client.head(url)
        if r.status_code in (403, 405, 501) or r.status_code >= 400:
            r = client.get(url)
        return (r.status_code < 400, str(r.status_code))
    except httpx.HTTPError as e:
        return False, type(e).__name__


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    ok = bad = 0
    with SessionLocal() as db, httpx.Client(follow_redirects=True, timeout=10, headers=HEADERS) as client:
        for r in db.scalars(select(LearningResource)):
            good, info = probe(client, r.url)
            print(f"{'OK  ' if good else 'FAIL'} {info:>18}  {r.url}")
            if good:
                ok += 1
                if not args.dry_run:
                    r.is_verified, r.verified_on = True, date.today().isoformat()
            else:
                bad += 1
                if not args.dry_run:
                    r.is_verified, r.verified_on = False, None
        if not args.dry_run:
            db.commit()
    print(f"\n{ok} reachable, {bad} unreachable")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
