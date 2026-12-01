#!/bin/sh
# Check the Android release key before the long build, and write it where the build reads it.
#   sh packaging/android/check-key.sh OUT_KEYSTORE
# Reads the four secrets from the environment, as android-release.yml passes them:
#   KEYSTORE_B64  STORE_PASSWORD  KEY_ALIAS  KEY_PASSWORD
# Each mistake gets its own plain message (docs/android-signing.md says how to fix it), instead of an error from
# Gradle at the end of a 15-minute build. Never prints a secret.
set -u
OUT="$1"
fail() { echo "::error::$1 (see docs/android-signing.md)"; rm -f "$OUT"; exit 1; }

# 1. the keystore: base64, forgiving of line breaks, spaces, Windows line ends and certutil's BEGIN/END lines
printf '%s' "${KEYSTORE_B64:-}" | grep -v -- '-----' | tr -d ' \t\r\n' > "$OUT.b64"
[ -s "$OUT.b64" ] || { rm -f "$OUT.b64"; fail "ANDROID_KEYSTORE is empty"; }
if ! base64 -d "$OUT.b64" > "$OUT" 2>/dev/null; then
  rm -f "$OUT.b64"
  fail "ANDROID_KEYSTORE isn't base64 text. Make it with: base64 -w0 inkline-release.keystore > keystore.b64, and paste all of keystore.b64"
fi
rm -f "$OUT.b64"

# encoded twice (base64 run on keystore.b64 rather than on the keystore): it decodes to base64 text, not a keystore.
# Decode it once more and go on, saying so.
if ! LC_ALL=C grep -q '[^A-Za-z0-9+/=[:space:]]' "$OUT" && tr -d ' \t\r\n' < "$OUT" | base64 -d > "$OUT.2" 2>/dev/null &&
   [ -s "$OUT.2" ]; then
  mv "$OUT.2" "$OUT"
  echo "::warning::ANDROID_KEYSTORE was base64-encoded twice; it was decoded twice. Next time paste the output of: base64 -w0 inkline-release.keystore"
fi
rm -f "$OUT.2"

# 2. the keystore password opens it (and it's a keystore at all). keytool's own words are shown too: they never
#    include a password.
LIST=$(keytool -list -v -keystore "$OUT" -storepass "${STORE_PASSWORD:-}" 2>&1) || {
  WHY=$(printf '%s\n' "$LIST" | grep -m1 -i 'error\|exception' | sed 's/^keytool error: //')
  case "$LIST" in
    *password*|*Password*) fail "ANDROID_KEYSTORE_PASSWORD doesn't open the keystore (keytool: ${WHY:-no reason given})" ;;
    *) fail "ANDROID_KEYSTORE doesn't hold a keystore: it decodes to $(wc -c < "$OUT") bytes that keytool can't read (keytool: ${WHY:-no reason given}). Make it again with: base64 -w0 inkline-release.keystore > keystore.b64" ;;
  esac
}

# 3. the alias names a key in it
ALIASES=$(printf '%s\n' "$LIST" | sed -n 's/^Alias name: //p' | tr '\n' ' ')
printf '%s\n' "$LIST" | grep -qx "Alias name: ${KEY_ALIAS:-}" ||
  fail "ANDROID_KEY_ALIAS doesn't name a key in the keystore; the keys in it are named: ${ALIASES:-none}"

# 4. the key password: a PKCS12 keystore (keytool's default since Java 9) has no key password of its own, so it must be
#    the keystore password; an older JKS keystore's key may have its own, which reading the key checks
TYPE=$(printf '%s\n' "$LIST" | sed -n 's/^Keystore type: //p')
if [ "$TYPE" = PKCS12 ]; then
  [ "${KEY_PASSWORD:-}" = "${STORE_PASSWORD:-}" ] ||
    fail "ANDROID_KEY_PASSWORD must be the same as ANDROID_KEYSTORE_PASSWORD: this is a PKCS12 keystore, whose key has no password of its own"
elif ! keytool -certreq -keystore "$OUT" -storepass "${STORE_PASSWORD:-}" -alias "${KEY_ALIAS:-}" \
       -keypass "${KEY_PASSWORD:-}" -file /dev/null > /dev/null 2>&1; then
  fail "ANDROID_KEY_PASSWORD doesn't unlock the key ${KEY_ALIAS:-}"
fi
echo "The release key is ready: a $TYPE keystore with the key ${KEY_ALIAS:-}."
