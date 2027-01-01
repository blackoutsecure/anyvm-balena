#!/usr/bin/env bash
set -euo pipefail

destination="${1:?Supply an installation directory}"
archive="$destination/balena-cli.tar.gz"
curl -fsSL --retry 2 \
  https://balena-cli.s3.us-east-1.amazonaws.com/versions/25.2.46/ef9c57c/balena-v25.2.46-ef9c57c-linux-x64.tar.gz \
  -o "$archive"
printf '3cf846b631b4e931fbf7395f9db3fdde12178dea8d70d7b4218459649893fe1a  %s\n' "$archive" | sha256sum -c -
tar -xzf "$archive" -C "$destination"
