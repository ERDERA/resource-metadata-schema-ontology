#!/usr/bin/env bash
# Build the ERDERA resource metadata ontology with ROBOT (http://robot.obolibrary.org/).
#
#   ./generateOntology.sh [version]      version defaults to today's date (YYYY-MM-DD)
#
# Uses robot.sh or robot, whichever is on the PATH; set ROBOT=/path/to/robot to choose.
# The term lists in dependentOntologies/*_terms.txt (and vCard.txt) name exactly the terms that the
# ERDERA FDP schema (shapes/*.shacl) uses from each vocabulary. Keep them in step with the shapes.
set -euo pipefail
cd "$(dirname "$0")"

ROBOT="${ROBOT:-$(command -v robot.sh || command -v robot || true)}"
[ -n "${ROBOT}" ] || { echo "ROBOT not found: install it, or set ROBOT=/path/to/robot" >&2; exit 1; }
VERSION="${1:-$(date +%F)}"

extract() {  # method input term-file output
  "${ROBOT}" extract --method "$1" --input "$2" --term-file "$3" --output "$4"
}

extract TOP  dependentOntologies/dcat3.rdf              dependentOntologies/dcat3_terms.txt       results/dcat3_module.owl
extract TOP  dependentOntologies/dublin_core_terms.owl  dependentOntologies/dublin_core_terms.txt  results/dublin_core_module.owl
extract BOT  dependentOntologies/duo.owl                dependentOntologies/duo_terms.txt         results/duo_module.owl
extract BOT  dependentOntologies/edam.owl               dependentOntologies/edam_terms.txt        results/edam_module.owl
extract TOP  dependentOntologies/foaf-20140114.rdf      dependentOntologies/foaf_terms.txt        results/foaf_module.owl
extract BOT  dependentOntologies/sio-release.owl        dependentOntologies/sio_terms.txt         results/sio_module.owl
extract TOP  dependentOntologies/schemaorg.owl          dependentOntologies/schemaorg_terms.txt   results/schemaorg_module.owl
extract STAR dependentOntologies/vCard.rdf              dependentOntologies/vCard.txt             results/vcard_module.owl
# ODRL also declares its terms as SKOS concepts; MIREOT takes only the term and its annotations.
"${ROBOT}" extract --method MIREOT --input dependentOntologies/odrl22.rdf \
  --lower-terms dependentOntologies/odrl_terms.txt --intermediates none \
  --output results/odrl_module.owl

# The ERDERA terms, plus the HealthDCAT-AP and DPV terms the schema uses. Those two vocabularies
# have no OWL release that ROBOT can extract from cleanly, so their terms are declared here, each
# with rdfs:isDefinedBy pointing to its own vocabulary.
"${ROBOT}" template --template extension/ejprd-schema-template.csv \
  --ontology-iri "https://w3id.org/ejp-rd/vocabulary" \
  --input dependentOntologies/dcat3.rdf \
  --prefix "ejprd: https://w3id.org/ejp-rd/vocabulary#" \
  --prefix "dcat: http://www.w3.org/ns/dcat#" \
  --prefix "duo: http://purl.obolibrary.org/obo/" \
  --prefix "obo: http://purl.obolibrary.org/obo/" \
  --prefix "edam: http://edamontology.org/" \
  --prefix "owl: http://www.w3.org/2002/07/owl#" \
  --prefix "rdfs: http://www.w3.org/2000/01/rdf-schema#" \
  --prefix "xsd: http://www.w3.org/2001/XMLSchema#" \
  --prefix "schema: https://schema.org/" \
  --prefix "sio: http://semanticscience.org/resource/" \
  --prefix "vcard: http://www.w3.org/2006/vcard/ns#" \
  --prefix "healthdcatap: http://healthdataportal.eu/ns/health#" \
  --prefix "dpv: https://w3id.org/dpv#" \
  --prefix "pd: https://w3id.org/dpv/pd#" \
  --output extension/extension.owl

"${ROBOT}" merge --include-annotations true \
  --input extension/extension.owl \
  --input results/dcat3_module.owl \
  --input results/dublin_core_module.owl \
  --input results/duo_module.owl \
  --input results/edam_module.owl \
  --input results/foaf_module.owl \
  --input results/sio_module.owl \
  --input results/schemaorg_module.owl \
  --input results/vcard_module.owl \
  --input results/odrl_module.owl \
  annotate \
  --ontology-iri "https://w3id.org/ejp-rd/vocabulary" \
  --annotation http://purl.org/dc/terms/title "ERDERA resource metadata schema ontology" \
  --annotation http://purl.org/dc/terms/description "The classes and properties of the ERDERA FAIR Data Point metadata schema, based on DCAT 3. The cardinalities are in the SHACL shapes (shapes/) and in the diagram (assets/)." \
  --link-annotation http://purl.org/dc/terms/license https://opensource.org/licenses/MIT \
  --annotation http://www.w3.org/2002/07/owl#versionInfo "${VERSION}" \
  --output ejprd_resource_metadata_ontology.owl

echo "Built ejprd_resource_metadata_ontology.owl, version ${VERSION}"
