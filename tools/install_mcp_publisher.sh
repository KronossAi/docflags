#!/usr/bin/env bash
set -euo pipefail

destination="${1:?pass an existing temporary directory}"
version=v1.8.41
checksum=19c312e8ca959461cdcd66dd64439a0cbfba0ba0ad546faf9ab2b69d66955821
archive="$destination/mcp-publisher.tar.gz"
curl --fail --location --silent --show-error \
  "https://github.com/modelcontextprotocol/registry/releases/download/$version/mcp-publisher_linux_amd64.tar.gz" \
  --output "$archive"
echo "$checksum  $archive" | sha256sum --check
tar -xzf "$archive" -C "$destination" mcp-publisher
