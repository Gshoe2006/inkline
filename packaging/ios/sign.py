"""Signing Inkline for the App Store, in CI (docs/ios.md says how to make each secret). Nothing here is needed for the
Simulator build or the unsigned .ipa.

    python3 packaging/ios/sign.py import-cert       IOS_CERT_P12 (base64 .p12 of the Apple Distribution
        certificate and its key) and IOS_CERT_PASSWORD into a keychain of its own; prints IOS_KEYCHAIN=… and
        IOS_SIGN_IDENTITY=… for the steps after it (as packaging/macos/sign.py does for the Mac's Developer ID)
    python3 packaging/ios/sign.py install-profile   IOS_PROVISIONING_PROFILE (base64 .mobileprovision, an App Store
        profile for io.github.gshoe2006.inkline) where Xcode looks; prints IOS_PROFILE=<its UUID>
    python3 packaging/ios/sign.py upload IPA        sends the .ipa to App Store Connect (for TestFlight) with the
        App Store Connect API key (APPLE_API_KEY_P8, APPLE_API_KEY_ID, APPLE_API_ISSUER: the same secrets the Mac's
        notarization uses)
    python3 packaging/ios/sign.py delete-keychain   removes the keychain again (IOS_KEYCHAIN)
"""

import base64
import importlib.util
import os
import plistlib
import secrets
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("mac_sign", os.path.join(os.path.dirname(HERE), "macos", "sign.py"))
mac_sign = importlib.util.module_from_spec(_spec)   # packaging/macos/sign.py: the keychain commands are the same
_spec.loader.exec_module(mac_sign)

BUNDLE_ID = "io.github.gshoe2006.inkline"
PROFILE_DIRS = ("~/Library/MobileDevice/Provisioning Profiles",                # Xcode 15 and older
                "~/Library/Developer/Xcode/UserData/Provisioning Profiles")    # Xcode 16 and newer


def parse_identity(find_identity_output):
    """The first "Apple Distribution" (or older "iPhone Distribution") identity `security find-identity` lists."""
    for line in find_identity_output.splitlines():
        if '"Apple Distribution:' in line or '"iPhone Distribution:' in line:
            return line.split('"')[1]
    return None


def profile_info(plist_bytes):
    """(UUID, name, team, application identifier) from a provisioning profile's decoded plist."""
    p = plistlib.loads(plist_bytes)
    ent = p.get("Entitlements", {})
    return p["UUID"], p.get("Name", ""), (p.get("TeamIdentifier") or [""])[0], ent.get("application-identifier", "")


def check_profile(info, team=None):
    """What's wrong with a profile for Inkline (None when nothing is): its app ID must be TEAM.io.github.gshoe2006.inkline."""
    _uuid, _name, prof_team, app_id = info
    if app_id != f"{prof_team}.{BUNDLE_ID}":
        return f"the profile is for {app_id or 'no app'}, not {prof_team}.{BUNDLE_ID}"
    if team and prof_team != team:
        return f"the profile is for team {prof_team}, but APPLE_TEAM_ID is {team}"
    return None


def upload_command(ipa, key_id, issuer):
    return ["xcrun", "altool", "--upload-app", "--type", "ios", "--file", ipa, "--apiKey", key_id,
            "--apiIssuer", issuer, "--output-format", "normal"]


def import_cert(env=None, out=sys.stdout):
    env = os.environ if env is None else env
    if not env.get("IOS_CERT_P12"):
        raise SystemExit("sign.py: no IOS_CERT_P12")
    tmp = env.get("RUNNER_TEMP") or tempfile.gettempdir()
    keychain = os.path.join(tmp, "inkline-ios-signing.keychain-db")
    p12 = os.path.join(tmp, "inkline-ios-cert.p12")
    with open(os.open(p12, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as f:
        f.write(base64.b64decode(env["IOS_CERT_P12"]))
    try:
        existing = [k.strip().strip('"') for k in
                    subprocess.run(["security", "list-keychains", "-d", "user"], check=True, capture_output=True,
                                   text=True).stdout.splitlines() if k.strip()]
        for cmd in mac_sign.keychain_commands(keychain, secrets.token_hex(16), p12, env.get("IOS_CERT_PASSWORD", ""),
                                              existing):
            mac_sign.run(cmd, capture=True)
    finally:
        os.remove(p12)
    identity = parse_identity(mac_sign.run(["security", "find-identity", "-v", "-p", "codesigning", keychain],
                                           capture=True).stdout)
    if not identity:
        raise SystemExit("sign.py: the certificate in IOS_CERT_P12 holds no Apple Distribution identity")
    print(f"IOS_KEYCHAIN={keychain}", file=out)
    print(f"IOS_SIGN_IDENTITY={identity}", file=out)


def install_profile(env=None, out=sys.stdout):
    env = os.environ if env is None else env
    if not env.get("IOS_PROVISIONING_PROFILE"):
        raise SystemExit("sign.py: no IOS_PROVISIONING_PROFILE")
    data = base64.b64decode(env["IOS_PROVISIONING_PROFILE"])
    with tempfile.NamedTemporaryFile(suffix=".mobileprovision", delete=False) as f:
        f.write(data)
    try:
        decoded = subprocess.run(["security", "cms", "-D", "-i", f.name], check=True, capture_output=True).stdout
    finally:
        os.remove(f.name)
    info = profile_info(decoded)
    wrong = check_profile(info, env.get("APPLE_TEAM_ID", "").strip() or None)
    if wrong:
        raise SystemExit(f"sign.py: {wrong}")
    for d in PROFILE_DIRS:
        d = os.path.expanduser(d)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, f"{info[0]}.mobileprovision"), "wb") as f:
            f.write(data)
    print(f"sign.py: installed the profile \"{info[1]}\" ({info[0]}) for {info[3]}", file=sys.stderr)
    print(f"IOS_PROFILE={info[0]}", file=out)


def upload(ipa, env=None):
    env = os.environ if env is None else env
    key, key_id, issuer = env.get("APPLE_API_KEY_P8"), env.get("APPLE_API_KEY_ID"), env.get("APPLE_API_ISSUER")
    if not (key and key_id and issuer):
        raise SystemExit("sign.py: no App Store Connect API key (APPLE_API_KEY_P8, APPLE_API_KEY_ID, APPLE_API_ISSUER)")
    with tempfile.TemporaryDirectory(prefix="inkline-asc-") as keys:
        mac_sign.notary_credentials(env, keys)   # writes AuthKey_<id>.p8 there (from base64 or PEM text)
        subprocess.run(upload_command(ipa, key_id, issuer), check=True, env={**env, "API_PRIVATE_KEYS_DIR": keys})


def delete_keychain(env=None):
    keychain = (os.environ if env is None else env).get("IOS_KEYCHAIN")
    if keychain and os.path.exists(keychain):
        subprocess.run(["security", "delete-keychain", keychain])


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "import-cert":
        import_cert()
    elif what == "install-profile":
        install_profile()
    elif what == "upload" and len(sys.argv) == 3:
        upload(sys.argv[2])
    elif what == "delete-keychain":
        delete_keychain()
    else:
        raise SystemExit(__doc__)
