#!/bin/bash
# Signs the watch app on this computer (macOS/Linux), so the signed .bin, which contains the
# watch's UDID, never has to be uploaded anywhere.
#
#   tools/watch-signing.sh init                 create the key and mykey.csr (once)
#   tools/watch-signing.sh sign <artifact-dir>  sign VietWatchNav-unsigned.bin from GitHub Actions
#
# Everything is kept in signing/ (ignored by git). WATCH_SIGNING_DIR overrides the folder,
# WATCH_PACKAGE the watch package name.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
DIR="${WATCH_SIGNING_DIR:-$REPO/signing}"
PACKAGE="${WATCH_PACKAGE:-com.vietwatchnav.watch}"
CERT="$DIR/mykey-debug.cer"
PROFILE="$DIR/profiles/$PACKAGE.p7b"

fail() { echo "LOI: $*" >&2; exit 1; }

init() {
  [ ! -e "$DIR/mykey.p12" ] || fail "$DIR/mykey.p12 da co, khong ghi de."
  command -v openssl >/dev/null || fail "Khong tim thay openssl."
  umask 077
  mkdir -p "$DIR/profiles"
  local tmp subject="/C=VN/O=VietWatchNav/OU=VietWatchNav/CN=mykey"
  tmp="$(mktemp -d)"
  # shellcheck disable=SC2064
  trap "rm -rf '$tmp'" EXIT
  openssl rand -hex 16 | tr -d '\n' > "$DIR/password.txt"
  openssl ecparam -name prime256v1 -genkey -noout -out "$tmp/key.pem"
  openssl req -new -key "$tmp/key.pem" -sha256 -subj "$subject" -out "$DIR/mykey.csr"
  openssl req -new -x509 -key "$tmp/key.pem" -sha256 -days 3650 -subj "$subject" -out "$tmp/self.pem"
  openssl pkcs12 -export -inkey "$tmp/key.pem" -in "$tmp/self.pem" -name mykey \
    -out "$DIR/mykey.p12" -passout "file:$DIR/password.txt"
  echo "Da tao khoa. Upload file nay len AppGallery Connect: $DIR/mykey.csr"
}

sign() {
  local src="${1:-}" pass out="$DIR/VietWatchNav.bin"
  [ -n "$src" ] || fail "Thieu thu muc artifact. Vi du: tools/watch-signing.sh sign ~/Downloads/VietWatchNav-GT2-46mm-watch-bin"
  local file
  for file in "$src/VietWatchNav-unsigned.bin" "$src/hap-sign-tool.jar" "$src/check-watch-bin.py" \
              "$DIR/mykey.p12" "$DIR/password.txt" "$CERT" "$PROFILE"; do
    [ -f "$file" ] || fail "Khong thay file: $file"
  done
  command -v java >/dev/null || fail "Khong tim thay Java."
  pass="$(cat "$DIR/password.txt")"
  rm -f "$out"
  java -jar "$src/hap-sign-tool.jar" sign-app -mode localSign \
    -keyAlias mykey -keyPwd "$pass" -keystoreFile "$DIR/mykey.p12" -keystorePwd "$pass" \
    -appCertFile "$CERT" -profileFile "$PROFILE" \
    -inFile "$src/VietWatchNav-unsigned.bin" -inForm bin -signAlg SHA256withECDSA -outFile "$out"
  [ -f "$out" ] || fail "Ky khong thanh cong."
  python3 "$src/check-watch-bin.py" "$out"
  echo "File da ky (khong chia se, co chua UDID): $out"
}

case "${1:-}" in
  init) init ;;
  sign) shift; sign "$@" ;;
  *) sed -n '2,11p' "$0"; exit 1 ;;
esac
