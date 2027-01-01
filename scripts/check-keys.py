#!/usr/bin/env python3
"""Check the public keys in static/keys/ against the values the pages print."""

import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
FILES = {"avb_pkmd.bin", "avb.pub.pem", "factory.allowed_signers", "factory.allowed_signers.ed25519.sig", "apps.0.pub",
         "attestation.json", "attestation.json.sig"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(args):
    result = subprocess.run(args, capture_output=True, text=True)
    require(result.returncode == 0, f"{args[0]} failed: {result.stderr.strip()}")
    return result.stdout


def check(output):
    keys, built = ROOT / "static/keys", output / "keys"
    for base in (keys, built):
        require({p.name for p in base.iterdir()} == FILES, f"Unexpected or missing files in {base}")
    for name in FILES:
        data = (keys / name).read_bytes()
        require(data == (built / name).read_bytes(), f"Build changed {name}")
        require(b"PRIVATE" not in data, f"Private material: {name}")
    page = (ROOT / "content/documentation/keys.md").read_text()
    install = (ROOT / "content/install/cli.md").read_text()
    chooser = (ROOT / "content/install.md").read_text()
    developers = (ROOT / "content/documentation/app-developers.md").read_text()

    # avb_pkmd.bin is the PEM key in AVB's binary form: bit length, n0inv, modulus, r^2 mod n.
    avb = (keys / "avb_pkmd.bin").read_bytes()
    bits, n0inv = struct.unpack(">II", avb[:8])
    size = bits // 8
    require(bits == 4096 and len(avb) == 8 + 2 * size, "avb_pkmd.bin is not an RSA-4096 AVB key")
    modulus = int(run(["openssl", "rsa", "-pubin", "-in", str(keys / "avb.pub.pem"), "-noout", "-modulus"]).split("=")[1], 16)
    require(int.from_bytes(avb[8:8 + size], "big") == modulus, "avb_pkmd.bin and avb.pub.pem differ")
    require((n0inv * modulus) % 2**32 == 2**32 - 1, "avb_pkmd.bin has a wrong n0inv")
    require(int.from_bytes(avb[8 + size:], "big") == pow(2, 2 * bits, modulus), "avb_pkmd.bin has a wrong r^2")
    avb_id = hashlib.sha256(avb).hexdigest()
    require(all(avb_id in text for text in (page, install, chooser, developers)), "A page lacks the verified boot key ID")

    # The P-521 key first, then the Ed25519 key before it, which signed the file as the proof of the change.
    signers = (keys / "factory.allowed_signers").read_text()
    require(re.fullmatch(r"diamaneos ecdsa-sha2-nistp521 [A-Za-z0-9+/=]+\ndiamaneos ssh-ed25519 [A-Za-z0-9+/=]+\n", signers),
            "factory.allowed_signers is not the P-521 line, then the Ed25519 line")
    current, earlier = signers.splitlines()
    require(current in page and earlier in page, "The page lacks a factory key line")
    prints = [line.split()[1] for line in run(["ssh-keygen", "-lf", str(keys / "factory.allowed_signers")]).splitlines()]
    require(len(prints) == 2 and all(p in page for p in prints) and prints[0] in install and prints[1] not in install,
            "The pages lack a factory key fingerprint, or the install guide names the earlier one")
    with tempfile.TemporaryDirectory() as temp:
        # The proof is in its own namespace, so it never passes for a factory image signature.
        for trusted, data, namespace, ok in ((earlier, signers, "allowed signers", True),
                                             (current, signers, "allowed signers", False),
                                             (earlier, signers + "x", "allowed signers", False),
                                             (earlier, signers, "factory images", False)):
            (Path(temp) / "trusted").write_text(trusted + "\n")
            result = subprocess.run(["ssh-keygen", "-Y", "verify", "-f", str(Path(temp) / "trusted"), "-I", "diamaneos",
                                     "-n", namespace, "-s", str(keys / "factory.allowed_signers.ed25519.sig")],
                                    input=data.encode(), capture_output=True)
            require((result.returncode == 0) == ok, "The rotation proof does not verify with the Ed25519 key alone")

    # The signed list of verified boot keys for app servers. They refuse a list older than the one they have, so one
    # with a time in the future would lock out every later list.
    def signed(trusted, data, namespace):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "trusted").write_text(trusted + "\n")
            return subprocess.run(["ssh-keygen", "-Y", "verify", "-f", str(Path(temp) / "trusted"), "-I", "diamaneos",
                                   "-n", namespace, "-s", str(keys / "attestation.json.sig")],
                                  input=data, capture_output=True).returncode == 0
    data = (keys / "attestation.json").read_bytes()
    require(signed(current, data, "attestation keys"), "attestation.json is not signed with the P-521 factory key")
    require(not signed(earlier, data, "attestation keys") and not signed(current, data + b" ", "attestation keys")
            and not signed(current, data, "factory images"), "The signature of attestation.json passes for something else")
    listed = json.loads(data)
    require(isinstance(listed, dict) and set(listed) == {"verifiedBootKeys", "timestamp"}, "attestation.json has other fields")
    require(listed["verifiedBootKeys"] == [avb_id], "attestation.json does not list exactly the verified boot key")
    require(type(listed["timestamp"]) is int and 1798000000 < listed["timestamp"] <= time.time(),
            "attestation.json has no valid time, or one in the future")
    example = f"echo '{current}' > factory.p521"
    require(example in developers and prints[0] in developers and prints[1] not in developers,
            "The page for app developers lacks the current factory key")

    catalog = (keys / "apps.0.pub").read_text().splitlines()
    require(len(catalog) == 2 and catalog[0] == "untrusted comment: signify public key", "apps.0.pub is not a signify key")
    require(catalog[1] in page, "The page lacks the catalog key")

    conf = (ROOT / "server/nginx/website.conf").read_text()
    allowed = re.search(r"\^/keys/\(\?:([^)]*)\)\$", conf)
    require(allowed and set(allowed.group(1).replace("\\.", ".").split("|")) == FILES, "nginx /keys/ list differs from static/keys/")
    print(f"ok    {len(FILES)} public key files: exact output copies, AVB forms agree, the rotation proof and the list of boot keys verify, the pages print their IDs, nginx lists them")


if __name__ == "__main__":
    try:
        check(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "public")
    except (ValueError, OSError, IndexError) as exc:
        print(f"FAIL  public keys: {exc}", file=sys.stderr)
        sys.exit(1)
