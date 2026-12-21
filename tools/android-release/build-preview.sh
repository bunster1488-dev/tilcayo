#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
work="${1:?workspace}" name="${2:-3.9.80}" code="${3:-3000001}"
mkdir -p "$work"
work="$(cd "$work" && pwd)"
apktool="${APKTOOL_JAR:-$work/apktool.jar}"
if [[ ! -f "$apktool" ]]; then
  curl --fail --silent --show-error --location --max-time 90 \
    https://github.com/iBotPeaches/Apktool/releases/download/v3.0.3/apktool_3.0.3.jar -o "$apktool"
fi
printf '%s  %s\n' dbf930b076c6b9be08d57c449cacefc3bdd6b71ebd59b3066fc0e1f5b14f9423 "$apktool" | sha256sum -c -
base="$work/play-original.apk"
if [[ ! -f "$base" ]]; then
  curl --fail --silent --show-error --location --max-time 90 \
    https://github.com/bunster1488-dev/tilcayo/releases/download/v3.9.75/tilcayo-play.apk -o "$base"
fi
printf '%s  %s\n' 0f0880f1df86eccd77ab5931c8b6c8add5d42e976b93cc2bd6b2bbdbbc7fe8b6 "$base" | sha256sum -c -
tmp="$(mktemp -d "$work/build.XXXXXXXX")"
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/framework"
at() { java -jar "$apktool" "$@" --frame-path "$tmp/framework" --jobs 2; }
at d --no-res -o "$tmp/decoded" "$base"
python3 "$root/patch_play.py" "$tmp/decoded"
at b -o "$tmp/patched.apk" "$tmp/decoded"
at d --no-res -o "$tmp/recheck" "$tmp/patched.apk"
python3 "$root/verify_play.py" "$base" "$tmp/patched.apk" "$tmp/recheck"
python3 "$root/version_binary_apk.py" "$tmp/patched.apk" "$work/play-unsigned.apk" "$name" "$code"
