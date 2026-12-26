#!/usr/bin/env bash
# Download Apache Synapse 3.0.2 into runtime/ and install this project's mediation config.
# The binary is not committed. Java 8 is required (this machine's default JDK).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DIST="$ROOT/runtime/synapse-3.0.2"
ARCHIVE="$ROOT/runtime/synapse-distribution-3.0.2-bin.tar.gz"
URL="https://archive.apache.org/dist/synapse/3.0.2/synapse-distribution-3.0.2-bin.tar.gz"

mkdir -p "$ROOT/runtime"

if [[ ! -x "$DIST/bin/synapse.sh" ]]; then
  echo "Downloading Apache Synapse 3.0.2..."
  curl -fL --retry 3 -o "$ARCHIVE" "$URL"
  tar -xzf "$ARCHIVE" -C "$ROOT/runtime"
fi

cp "$ROOT/esb/synapse.xml" "$DIST/repository/conf/synapse-config/synapse.xml"

# If Axis2 has no JSON builder, a POST with Content-Type application/json
# fails while Synapse tries to parse the body. BinaryBuilder relays the bytes.
# Skip the patch when this Synapse build does not ship that class.
if grep -q 'ecommerce-esb json pass-through' "$DIST/repository/conf/axis2.xml"; then
  echo "axis2.xml JSON builders already present"
elif jar tf "$DIST"/lib/*.jar 2>/dev/null | grep -q 'org/apache/axis2/format/BinaryBuilder.class'; then
  python3 - "$DIST/repository/conf/axis2.xml" << 'PY'
import sys
from pathlib import Path
path = Path(sys.argv[1])
text = path.read_text()
snippet = """
        <!-- ecommerce-esb json pass-through -->
        <messageBuilder contentType="application/json" class="org.apache.axis2.format.BinaryBuilder"/>
        <messageFormatter contentType="application/json" class="org.apache.axis2.format.BinaryFormatter"/>
"""
needle = "<messageBuilders>"
if needle not in text:
    raise SystemExit("axis2.xml has no messageBuilders section")
path.write_text(text.replace(needle, needle + snippet, 1))
print("Patched axis2.xml JSON builders")
PY
else
  echo "BinaryBuilder is not in this Synapse distribution; leaving axis2.xml unchanged"
fi

echo "Synapse is ready at $DIST"
