"""The Android release checks its signing key before the long build (packaging/android/check-key.sh), and says
which secret is wrong in plain words: an earlier release failed after 15 minutes with Gradle's "Failed to read key
... null" because a PKCS12 keystore's key password wasn't its keystore password."""

import base64
import os
import shutil
import subprocess

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "packaging", "android", "check-key.sh")
pytestmark = pytest.mark.skipif(not shutil.which("keytool"), reason="needs a JDK's keytool")


def make_key(tmp_path, kind="PKCS12", store="storepass1", key=None):
    path = tmp_path / f"k-{kind}.keystore"
    subprocess.run(["keytool", "-genkeypair", "-keystore", str(path), "-storetype", kind, "-alias", "inkline",
                    "-keyalg", "RSA", "-keysize", "2048", "-validity", "30", "-dname", "CN=Test",
                    "-storepass", store, "-keypass", key or store], check=True, capture_output=True)
    return path.read_bytes()


def check(tmp_path, keystore_b64, store="storepass1", alias="inkline", key="storepass1"):
    out = tmp_path / "out.keystore"
    env = {**os.environ, "KEYSTORE_B64": keystore_b64, "STORE_PASSWORD": store, "KEY_ALIAS": alias,
           "KEY_PASSWORD": key}
    r = subprocess.run(["sh", SCRIPT, str(out)], capture_output=True, text=True, env=env)
    return r.returncode, r.stdout + r.stderr, out


def test_a_right_key_is_written_for_the_build(tmp_path):
    raw = make_key(tmp_path)
    code, said, out = check(tmp_path, base64.b64encode(raw).decode())
    assert code == 0 and "ready" in said and out.read_bytes() == raw


def test_line_breaks_and_windows_line_ends_are_forgiven(tmp_path):
    raw = make_key(tmp_path)
    text = base64.encodebytes(raw).decode().replace("\n", "\r\n")   # 76-character lines, as base64 without -w0
    assert check(tmp_path, text)[0] == 0
    certutil = "-----BEGIN CERTIFICATE-----\r\n" + text + "-----END CERTIFICATE-----\r\n"
    assert check(tmp_path, certutil)[0] == 0


@pytest.mark.parametrize("bad, message", [
    ("not base64 at all!", "isn't base64 text"),
    ("", "is empty"),
    (base64.b64encode(b"just some bytes, not a keystore").decode(), "doesn't hold a keystore"),
])
def test_a_bad_keystore_secret_is_named(tmp_path, bad, message):
    code, said, out = check(tmp_path, bad)
    assert code == 1 and message in said and "ANDROID_KEYSTORE" in said and not out.exists()


def test_a_wrong_keystore_password_is_named(tmp_path):
    code, said, _ = check(tmp_path, base64.b64encode(make_key(tmp_path)).decode(), store="wrong-one")
    assert code == 1 and "ANDROID_KEYSTORE_PASSWORD doesn't open" in said and "wrong-one" not in said


def test_a_wrong_alias_lists_the_keys_there(tmp_path):
    code, said, _ = check(tmp_path, base64.b64encode(make_key(tmp_path)).decode(), alias="Inkline")
    assert code == 1 and "ANDROID_KEY_ALIAS" in said and "inkline" in said


def test_pkcs12_needs_the_keystore_password_as_key_password(tmp_path):
    code, said, _ = check(tmp_path, base64.b64encode(make_key(tmp_path)).decode(), key="a-different-one")
    assert code == 1 and "must be the same as ANDROID_KEYSTORE_PASSWORD" in said and "a-different-one" not in said


def test_a_jks_key_with_its_own_password_is_checked(tmp_path):
    raw = make_key(tmp_path, kind="JKS", key="keypass22")
    b64 = base64.b64encode(raw).decode()
    assert check(tmp_path, b64, key="keypass22")[0] == 0
    code, said, _ = check(tmp_path, b64, key="storepass1")
    assert code == 1 and "ANDROID_KEY_PASSWORD doesn't unlock" in said


def test_a_keystore_encoded_twice_is_decoded_twice(tmp_path):
    raw = make_key(tmp_path)
    twice = base64.b64encode(base64.b64encode(raw)).decode()   # base64 run on keystore.b64, not on the keystore
    code, said, out = check(tmp_path, twice)
    assert code == 0 and "encoded twice" in said and out.read_bytes() == raw


def test_keytools_own_reason_is_shown(tmp_path):
    code, said, _ = check(tmp_path, base64.b64encode(b"just some bytes, not a keystore").decode())
    assert code == 1 and "keytool:" in said and "bytes that keytool can't read" in said
    code, said, _ = check(tmp_path, base64.b64encode(make_key(tmp_path)).decode(), store="wrong-one")
    assert code == 1 and "keytool:" in said and "wrong-one" not in said
