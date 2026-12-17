# ERDERA resource metadata schema ontology

The metadata that ERDERA FAIR Data Points (FDPs) publish about rare-disease resources: catalogs,
datasets, biobanks, patient registries, guidelines, data services and distributions. The ERDERA
Virtual Platform (VP) finds resources through this metadata.

This repository holds:

- **the ontology** (`ejprd_resource_metadata_ontology.owl`): every class and property the schema uses,
  with the ERDERA terms in the namespace `https://w3id.org/ejp-rd/vocabulary#`. It is based on
  [DCAT 3](https://www.w3.org/TR/vocab-dcat-3/);
- **the schema** (`shapes/*.shacl`): the SHACL shapes that ERDERA FDPs enforce, with the cardinalities;
- **the diagram** below, drawn from the shapes.

The shapes are maintained in [Sextans-Suite](https://github.com/wilkinsonlab/Sextans-Suite/tree/main/Sextans/FDP_Configs/ERDERA_Base/Schemas),
which installs them in ERDERA FDPs; `shapes/` holds a copy (`shapes/SOURCE` names the Sextans-Suite commit).
The shapes are the reference: the ontology and the diagram follow them.

## The schema at a glance

![The ERDERA metadata schema: record types, their properties and cardinalities](assets/erdera-schema.svg)

Bold properties are mandatory; `[min..max]` is how many values a record may have. A hollow arrow
means the record type also has every property of the type it points to: a Biobank, for example, has
the Biobank, Dataset and Resource properties. Blue arrows are the links from a parent record to its
children.

## Schema decisions

- **Record types.** Catalog, Dataset, Data Service and Guideline are `dcat:Resource`s and share the
  Resource properties. Biobank (`ejp:Biobank`) and Patient Registry (`ejp:PatientRegistry`) are Datasets.
  Guideline (`ejp:Guideline`) is a Resource but not a Dataset.
- **Distribution is not a `dcat:Resource`**, as in DCAT 3, so it does not inherit the Resource
  properties; it declares its own.
- **Links between records.** A Catalog links its Datasets, Biobanks and Patient Registries with
  `dcat:dataset`, its Guidelines with `dct:hasPart`, and its Data Services with `dcat:service`. A Dataset
  links its Distributions with `dcat:distribution`; a Distribution links the service that gives access
  to it with `dcat:accessService`.
- **Health properties.** Health category (`healthdcatap:healthCategory`, one of the 17 EHDS Article 51
  categories), health theme (`healthdcatap:healthTheme`), spatial coverage and personal data are optional
  on a Dataset, because not every ERDERA dataset is health data. They are mandatory on Biobanks and
  Patient Registries, which must include the health theme rare disease (`wd:Q55789681`), the spatial
  coverage `nuts:EU` and the personal data `pd:Health`.
- **A Data Service must have a type** (`dct:type`, an EDAM operation), because the VP lists only Data
  Services that have one.
- **A Distribution may have several access URLs**, as a fail-over. Its description is optional.
- **VP visibility.** `ejp:vpConnection` takes `ejp:VPDiscoverable` (list the resource on the VP); the
  ontology also defines `ejp:VPInvisible` (keep it off the VP).
- **Only real terms.** The schema uses only terms that exist in their vocabularies:
  `foaf:homepage` (not `foaf:homePage`), `vcard:hasURL` (not the legacy `vcard:url`), `vcard:Kind` for the
  contact point, `foaf:homepage` for the publisher's web address, and `pd:Health` (not `dpv:HealthData`).
  The VP's queries accept the old names while existing FDPs are updated.

How this schema compares with the Health-RI metadata schema, the intermediate target on the way to
HealthDCAT-AP, is in the
[ERDERA vs Health-RI report](https://github.com/wilkinsonlab/Sextans-Suite/blob/main/Sextans/FDP_Configs/ERDERA_vs_HealthRI_report.md).

## Vocabularies used

| Prefix | Vocabulary | How it gets into the ontology |
|---|---|---|
| `dcat:` | [DCAT 3](https://www.w3.org/TR/vocab-dcat-3/) | extracted with ROBOT |
| `dct:` | [DCMI Metadata Terms](https://www.dublincore.org/specifications/dublin-core/dcmi-terms/) | extracted with ROBOT |
| `foaf:` | [FOAF 0.99](http://xmlns.com/foaf/spec/20140114.html) | extracted with ROBOT |
| `vcard:` | [vCard Ontology](https://www.w3.org/TR/vcard-rdf/) | extracted with ROBOT |
| `odrl:` | [ODRL 2.2](https://www.w3.org/TR/odrl-vocab/) | extracted with ROBOT |
| `sio:` | [Semanticscience Integrated Ontology](https://github.com/MaastrichtU-IDS/semanticscience) | extracted with ROBOT |
| `edam:` | [EDAM](https://edamontology.org/) | extracted with ROBOT |
| `duo:`, `schema:` | [DUO](https://github.com/EBISPOT/DUO), [schema.org](https://schema.org/) | extracted with ROBOT (used by older ERDERA terms) |
| `healthdcatap:` | [HealthDCAT-AP](https://healthdataeu.pages.code.europa.eu/healthdcat-ap/) | declared in the template, with `rdfs:isDefinedBy` |
| `dpv:`, `pd:` | [Data Privacy Vocabulary](https://w3id.org/dpv) and its personal-data extension | declared in the template, with `rdfs:isDefinedBy` |

HealthDCAT-AP and DPV have no OWL release that ROBOT can extract from cleanly, so the few terms the
schema uses from them are declared in `extension/ejprd-schema-template.csv`.

## Building

The ontology is built with [ROBOT](http://robot.obolibrary.org/):

```bash
./generateOntology.sh [version]    # version defaults to today's date
```

1. `dependentOntologies/` holds the source vocabularies, and for each one a list of the terms the
   schema uses from it (`*_terms.txt`, `vCard.txt`).
2. ROBOT extracts those terms into `results/*_module.owl`.
3. ROBOT turns `extension/ejprd-schema-template.csv` (the ERDERA terms, plus the HealthDCAT-AP and DPV
   terms) into `extension/extension.owl`.
4. ROBOT merges everything into `ejprd_resource_metadata_ontology.owl` and adds its title, licence and version.

After a schema change in Sextans-Suite, copy the shapes and redraw the diagram (needs Python with
`rdflib`, and Graphviz):

```bash
shapes/sync_from_sextans.sh /path/to/Sextans-Suite
```

If the change uses a term from another vocabulary, add it to the term list for that vocabulary
(or to the template), and rebuild the ontology.

## Changes on 2026-12-17

The ontology was brought up to date with the ERDERA schema, which is the reference:

- DCAT 2 replaced by DCAT 3. The term lists now name exactly the terms the schema uses, so
  `dct:Location`, `dct:hasVersion` and `dct:isPartOf` are no longer in the ontology. The Dublin Core list
  also named `dct:keyword`, which Dublin Core does not define (DCAT's `dcat:keyword` is the real term).
- Biobank and Patient Registry are now subclasses of `dcat:Dataset` (they were direct subclasses of
  `dcat:Resource`).
- `ejp:VPDiscoverable` is no longer deprecated. `ejp:vpConnection` takes `ejp:VPDiscoverable` or
  `ejp:VPInvisible`, on any resource or Distribution.
- `ejp:populationCoverage` is an object property whose value is an annotation (`sio:SIO_001166`)
  labelled National, International, Regional or European. It was a string.
- `ejp:personalData` is deprecated in favour of `dpv:hasPersonalData`.
- Added: `foaf:name`, `vcard:hasURL`, `odrl:hasPolicy`, `healthdcatap:healthCategory`,
  `healthdcatap:healthTheme`, `dpv:hasPersonalData`, `pd:Health`, and the DCAT 3 and Dublin Core terms
  for Data Services and Distributions. The local declarations of `vcard:hasEmail` and `vcard:hasTelephone`,
  which the schema does not use, were removed.
- Added the shapes (`shapes/`), the diagram (`assets/`, `diagram/`) and ontology metadata (title,
  licence, version).

Mark Wilkinson made the schema decisions recorded here, among them that the schema is the reference
for this ontology, that the VP visibility values are both valid, that the cardinalities live in the
SHACL shapes, and that the contact point is a `vcard:Kind`.
