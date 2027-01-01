#!/usr/bin/env python3
"""Deterministic, stdlib-only wheel builder for kalaghar_lib.

Used as the DAB bundle artifact build command because jobs compute has no
pip/setuptools toolchain (the capstone 4.2 constraint: serverless compute blocks
installs outside managed environments). Produces
	dist/kalaghar_lib-0.1.0-py3-none-any.whl
with a correct RECORD (sha256 urlsafe-b64 digests), the same wheel layout the
4.2 hand-build produced. Run from this directory (the bundle runs it with
the artifact path as cwd).
"""
import base64
import hashlib
import os
import zipfile

NAME, VERSION = "kalaghar_lib", "0.1.0"
DIST_INFO = f"{NAME}-{VERSION}.dist-info"
FIXED_TIME = (2026, 12, 4, 0, 0, 0)  # deterministic zip timestamps

PKG_FILES = [
    "kalaghar_lib/__init__.py",
    "kalaghar_lib/profiling.py",
    "kalaghar_lib/delta_upsert.py",
    "kalaghar_lib/standardise.py",
]

METADATA = f"""Metadata-Version: 2.1
Name: kalaghar-lib
Version: {VERSION}
Summary: Kalaghar Art Exhibition - shared profiling, Delta upsert and standardisation helpers
"""

WHEEL = """Wheel-Version: 1.0
Generator: kalaghar build_whl.py
Root-Is-Purelib: true
Tag: py3-none-any
"""


def b64_digest(data: bytes) -> str:
    return base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()


VOLUME_DEST = os.environ.get(
    "KALAGHAR_WHL_VOLUME",
    "/Volumes/art_exhibition/ctl/libs/kalaghar_lib-0.1.0-py3-none-any.whl",
)


def deploy_volume_copy(whl: str) -> None:
    """Copy the fresh wheel to the managed volume that job environments install from.

    Serverless job environments cannot install bundle-relative wheel paths, so
    the bundle deploys the artifact-built wheel to ctl.libs and the job's
    kalaghar_env environment installs it from there (the volume path is stable
    across deploys, and every bundle deploy refreshes it from source).
    """
    if os.environ.get("KALAGHAR_WHL_SKIP_VOLUME"):
        print("KALAGHAR_WHL_SKIP_VOLUME set - skipping volume copy")
        return
    try:
        os.makedirs(os.path.dirname(VOLUME_DEST), exist_ok=True)
        with open(whl, "rb") as f, open(VOLUME_DEST, "wb") as out:
            out.write(f.read())
        print(f"copied wheel to {VOLUME_DEST}")
    except OSError as e:
        # Non-fatal: dist/ still has the wheel. Set KALAGHAR_WHL_SKIP_VOLUME when
        # building off-platform (e.g. on a laptop without volume access).
        print(f"WARNING: could not copy wheel to volume: {e}")


def build() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    contents = {p: open(os.path.join(here, p), "rb").read() for p in PKG_FILES}
    contents[f"{DIST_INFO}/METADATA"] = METADATA.encode()
    contents[f"{DIST_INFO}/WHEEL"] = WHEEL.encode()
    contents[f"{DIST_INFO}/top_level.txt"] = (NAME + "\n").encode()

    record = []
    for p in PKG_FILES + [f"{DIST_INFO}/METADATA", f"{DIST_INFO}/WHEEL", f"{DIST_INFO}/top_level.txt"]:
        data = contents[p]
        record.append(f"{p},sha256={b64_digest(data)},{len(data)}")
    record.append(f"{DIST_INFO}/RECORD,,")
    contents[f"{DIST_INFO}/RECORD"] = ("\n".join(record) + "\n").encode()

    dist = os.path.join(here, "dist")
    os.makedirs(dist, exist_ok=True)
    whl = os.path.join(dist, f"{NAME}-{VERSION}-py3-none-any.whl")
    with zipfile.ZipFile(whl, "w", zipfile.ZIP_DEFLATED) as z:
        for p in PKG_FILES + [f"{DIST_INFO}/METADATA", f"{DIST_INFO}/WHEEL",
                              f"{DIST_INFO}/top_level.txt", f"{DIST_INFO}/RECORD"]:
            info = zipfile.ZipInfo(p, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, contents[p])
    print(f"built {whl}")
    deploy_volume_copy(whl)
    return whl


if __name__ == "__main__":
    build()
