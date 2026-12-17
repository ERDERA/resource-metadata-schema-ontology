#!/usr/bin/env bash
# Copy the ERDERA SHACL shapes from a Sextans-Suite checkout, then redraw the diagram.
#
#   shapes/sync_from_sextans.sh [path to Sextans-Suite]     (default: ../Sextans-Suite)
#
# The shapes are maintained in Sextans-Suite (Sextans/FDP_Configs/ERDERA_Base/Schemas), which
# installs them in ERDERA FAIR Data Points. The copies here are for reference and for the diagram.
# If a shape starts using a term from another vocabulary, add it to the term lists in
# dependentOntologies/ and rebuild the ontology (generateOntology.sh).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
sextans="${1:-${here}/../../Sextans-Suite}"
src="${sextans}/Sextans/FDP_Configs/ERDERA_Base/Schemas"
[ -d "${src}" ] || { echo "No shapes at ${src}" >&2; exit 1; }
cp "${src}"/*.shacl "${here}/"
commit="$(git -C "${sextans}" log -1 --format='%h %cs' -- Sextans/FDP_Configs/ERDERA_Base/Schemas 2>/dev/null || echo unknown)"
echo "${commit}" > "${here}/SOURCE"
echo "Copied the shapes from Sextans-Suite (last change to them: ${commit})"
python3 "${here}/../diagram/build_diagram.py"
