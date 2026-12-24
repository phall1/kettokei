#!/bin/sh
# Install or update kettokei. Verifies the GitHub release checksum before replacing anything.
#   curl -fsSL https://raw.githubusercontent.com/phall1/kettokei/v0.1.0/install.sh | sh
set -eu

repo="${KETTOKEI_REPO:-phall1/kettokei}"
prefix="${KETTOKEI_PREFIX:-$HOME/.local}"
bindir="$prefix/bin"

platform=$(uname -sm) || exit 1
case "$platform" in
  "Linux x86_64") host=linux-x86_64 ;;
  "Linux aarch64") host=linux-arm64 ;;
  "Darwin arm64") host=macos-arm64 ;;
  "Darwin x86_64") host=macos-x86_64 ;;
  *) echo "kettokei: no prebuilt binary for $platform yet" >&2; exit 1 ;;
esac

api="https://api.github.com/repos/$repo/releases/latest"
json=$(curl -fsSL "$api") || {
  echo "kettokei: could not reach GitHub releases for $repo" >&2
  exit 1
}
tag=$(printf '%s\n' "$json" | sed -n 's/.*"tag_name": *"\([^"]*\)".*/\1/p' | head -n 1)
if [ -z "$tag" ]; then
  echo "kettokei: latest release had no tag" >&2
  exit 1
fi
ver=$tag
case "$ver" in
  v*) ver=${ver#v} ;;
esac
name="kettokei-${ver}-${host}"
base="https://github.com/$repo/releases/download/$tag"

tmp=$(mktemp -d "${TMPDIR:-/tmp}/kettokei.XXXXXX")
cleanup() { rm -rf "$tmp"; }
trap cleanup EXIT

echo "kettokei: downloading $tag ($name)"
curl -fsSL "$base/$name" -o "$tmp/$name"
curl -fsSL "$base/SHA256SUMS.txt" -o "$tmp/SHA256SUMS.txt"

grep "  ${name}\$" "$tmp/SHA256SUMS.txt" > "$tmp/one.sha256"
if [ ! -s "$tmp/one.sha256" ]; then
  echo "kettokei: SHA256SUMS.txt has no entry for $name" >&2
  exit 1
fi
if command -v sha256sum >/dev/null 2>&1; then
  (cd "$tmp" && sha256sum -c one.sha256)
elif command -v shasum >/dev/null 2>&1; then
  (cd "$tmp" && shasum -a 256 -c one.sha256)
else
  echo "kettokei: need sha256sum or shasum to verify the download" >&2
  exit 1
fi

mkdir -p "$bindir"
install_bin="$bindir/kettokei"
cp "$tmp/$name" "$install_bin.new"
chmod 755 "$install_bin.new"
mv -f "$install_bin.new" "$install_bin"

echo "kettokei: installed $install_bin"
case ":$PATH:" in
  *":$bindir:"*) ;;
  *) echo "kettokei: add $bindir to PATH if it is not already there" ;;
esac
"$install_bin" -V
