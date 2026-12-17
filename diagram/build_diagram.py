#!/usr/bin/env python3
"""Draw the ERDERA FDP metadata schema as a UML-style class diagram, from the SHACL shapes.

    python3 diagram/build_diagram.py          (needs rdflib, and Graphviz's `dot` on the PATH)

Reads shapes/*.shacl and writes assets/erdera-schema.dot and assets/erdera-schema.svg.

Each box is a record type (or a node it points to) with the properties its own shape declares, and
their cardinalities. A record type also has every property of the types above it (hollow arrows).
Solid arrows are links between records: the parent/child links the ERDERA configuration script
sets up (do_erdera_configuration.rb in Sextans-Suite), and properties whose value is another box.
"""
import pathlib
import subprocess
import sys

import rdflib
from rdflib.collection import Collection
from rdflib.namespace import RDF, SH

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHAPES = ROOT / "shapes"
OUT = ROOT / "assets" / "erdera-schema"

PREFIXES = {
    "dcat": "http://www.w3.org/ns/dcat#", "dct": "http://purl.org/dc/terms/", "foaf": "http://xmlns.com/foaf/0.1/",
    "vcard": "http://www.w3.org/2006/vcard/ns#", "ejp": "https://w3id.org/ejp-rd/vocabulary#",
    "healthdcatap": "http://healthdataportal.eu/ns/health#", "dpv": "https://w3id.org/dpv#",
    "pd": "https://w3id.org/dpv/pd#", "odrl": "http://www.w3.org/ns/odrl/2/", "sio": "http://semanticscience.org/resource/",
    "xsd": "http://www.w3.org/2001/XMLSchema#", "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "wd": "http://www.wikidata.org/entity/", "nuts": "http://data.europa.eu/nuts/code/",
    "hc": "https://hdeu-dcat.data.health.europa.eu/resource/authority/healthcategories/",
}


def curie(iri):
    iri = str(iri)
    for p, ns in PREFIXES.items():
        if iri.startswith(ns):
            return f"{p}:{iri[len(ns):]}"
    return iri


# The boxes, top to bottom. kind: dcat (DCAT), ejp (ERDERA), other (other vocabularies).
BOXES = {
    "dcat:Resource": ("dcat", "Any ERDERA resource"),
    "dcat:Catalog": ("dcat", ""),
    "dcat:Dataset": ("dcat", ""),
    "dcat:DataService": ("dcat", ""),
    "ejp:Guideline": ("ejp", ""),
    "ejp:Biobank": ("ejp", ""),
    "ejp:PatientRegistry": ("ejp", ""),
    "dcat:Distribution": ("dcat", "Not a dcat:Resource"),
    "foaf:Organization": ("other", "The publisher"),
    "vcard:Kind": ("other", "The contact point"),
    "sio:SIO_001166": ("other", "annotation (population coverage)"),
}
# Which schema extends which (the FDP schema "extends" set by the configuration script).
EXTENDS = {
    "dcat:Catalog": "dcat:Resource", "dcat:Dataset": "dcat:Resource", "dcat:DataService": "dcat:Resource",
    "ejp:Guideline": "dcat:Resource", "ejp:Biobank": "dcat:Dataset", "ejp:PatientRegistry": "dcat:Dataset",
}
# Parent/child links between records, set by the configuration script (FDP resource "children").
CHILD_LINKS = [
    ("dcat:Catalog", "dcat:dataset", "dcat:Dataset", "Datasets, Biobanks and Patient Registries"),
    ("dcat:Catalog", "dct:hasPart", "ejp:Guideline", ""),
    ("dcat:Catalog", "dcat:service", "dcat:DataService", ""),
    ("dcat:Dataset", "dcat:distribution", "dcat:Distribution", ""),
    ("dcat:Distribution", "dcat:accessService", "dcat:DataService", ""),
]
# Properties whose value is a record drawn as a box, though the shape only says "an IRI".
REFERENCES = {"dcat:servesDataset": "dcat:Dataset"}

COLOURS = {"dcat": ("#2f6db5", "#e8f0fa"), "ejp": ("#b8641d", "#fbefe3"), "other": ("#5d6570", "#eef0f2")}
FONT = "Helvetica,Arial,sans-serif"


def load():
    g = rdflib.Graph()
    for f in sorted(SHAPES.glob("*.shacl")):
        g.parse(f, format="turtle")
    return g


def card(lo, hi):
    lo = lo or 0
    if hi is None:
        return f"{lo}..*"
    return "1" if (lo, hi) == (1, 1) else f"{lo}..{hi}"


def describe(g, ps):
    """One property shape -> (path, min, max, range text, target box or None, extra note)."""
    path = curie(g.value(ps, SH.path))
    lo = g.value(ps, SH.minCount)
    hi = g.value(ps, SH.maxCount)
    lo, hi = (int(lo) if lo is not None else None), (int(hi) if hi is not None else None)
    node = g.value(ps, SH.node)
    target = None
    if node is not None:
        target = curie(g.value(node, SH.targetClass))
    elif path in REFERENCES:
        target = REFERENCES[path]
    rng = ""
    if g.value(ps, SH.datatype) is not None:
        rng = curie(g.value(ps, SH.datatype))
    elif g.value(ps, SH.nodeKind) == SH.IRI:
        rng = "IRI"
    elif g.value(ps, SH.nodeKind) == SH.Literal:
        rng = "Literal"
    note = ""
    lst = g.value(ps, SH["in"])
    if lst is not None:
        vals = [curie(v) if isinstance(v, rdflib.URIRef) else str(v) for v in Collection(g, lst)]
        if path == "healthdcatap:healthCategory":
            note = f"one of the {len(vals)} EHDS health categories (hc:)"
        else:
            note = "one of " + ", ".join(vals)
    hv = g.value(ps, SH.hasValue)
    if hv is not None:  # a required value makes the property mandatory
        note = f"must include {curie(hv)}"
        lo = max(lo or 0, 1)
    return path, lo, hi, rng, target, note


def collect(g):
    """box -> {path: [min, max, range, target, note]}, merging the shapes that target the same class."""
    props = {b: {} for b in BOXES}
    order = {b: [] for b in BOXES}
    for shape in g.subjects(RDF.type, SH.NodeShape):
        cls = g.value(shape, SH.targetClass)
        if cls is None or curie(cls) not in BOXES:
            continue
        box = curie(cls)
        for ps in g.objects(shape, SH.property):
            path, lo, hi, rng, target, note = describe(g, ps)
            if path not in props[box]:
                props[box][path] = [lo, hi, rng, target, note]
                order[box].append(path)
            else:  # the same class's shapes repeated (e.g. biobank.shacl and patient-registry.shacl)
                cur = props[box][path]
                cur[0] = lo if cur[0] is None else cur[0] if lo is None else max(cur[0], lo)
                cur[1] = hi if cur[1] is None else cur[1] if hi is None else min(cur[1], hi)
                cur[2], cur[3], cur[4] = cur[2] or rng, cur[3] or target, cur[4] or note
    # A Biobank / Patient Registry shape only tightens Dataset properties: show the combined cardinality.
    for box, parent in EXTENDS.items():
        for path, cur in props[box].items():
            base = props[parent].get(path)
            if base:
                lo = max(cur[0] or 0, base[0] or 0)
                hi = base[1] if cur[1] is None else cur[1]
                cur[0], cur[1], cur[2] = lo, hi, cur[2] or base[2]
    return props, order


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def box_label(name, kind, subtitle, rows):
    line, fill = COLOURS[kind]
    head = f'<B>{esc(name)}</B>'
    if subtitle:
        head += f'<BR/><FONT POINT-SIZE="9">{esc(subtitle)}</FONT>'
    out = [f'<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="3" COLOR="{line}" BGCOLOR="white">',
           f'<TR><TD BGCOLOR="{fill}" ALIGN="CENTER" CELLPADDING="5">{head}</TD></TR>']
    if not rows:
        rows = [("", "", "", "", False)]
    body = []
    for path, rng, c, note, mandatory in rows:
        text = f"{esc(path)}" + (f" : {esc(rng)}" if rng else "") + (f"  [{c}]" if c else "")
        if mandatory:
            text = f"<B>{text}</B>"
        if note:
            text += f'<BR/><FONT POINT-SIZE="8" COLOR="#555555">   {esc(note)}</FONT>'
        body.append(text)
    out.append('<TR><TD ALIGN="LEFT" BALIGN="LEFT">' + "<BR/>".join(body) + "</TD></TR>")
    out.append("</TABLE>")
    return "<" + "".join(out) + ">"


def build_dot(props, order):
    nid = {b: f"n{i}" for i, b in enumerate(BOXES)}
    lines = ["digraph ERDERA {",
             f'  graph [rankdir=TB, nodesep=0.45, ranksep=0.7, fontname="{FONT}", fontsize=11, '
             'label="ERDERA FAIR Data Point metadata schema (DCAT 3). Bold: mandatory; [min..max] cardinality. '
             'Hollow arrow: has all the properties of the box it points to. '
             'Blue arrow: the parent record links to its children.", labelloc=b, pad=0.3];',
             f'  node [shape=plain, fontname="{FONT}", fontsize=10];',
             f'  edge [fontname="{FONT}", fontsize=9, color="#444444"];']
    assoc = []
    for box, (kind, sub) in BOXES.items():
        rows = []
        for path in sorted(order[box], key=lambda p: (-(props[box][p][0] or 0), p)):
            lo, hi, rng, target, note = props[box][path]
            if target:
                assoc.append((box, path, target, card(lo, hi)))
                continue
            rows.append((path, rng, card(lo, hi), note, (lo or 0) >= 1))
        lines.append(f"  {nid[box]} [label={box_label(box, kind, sub, rows)}];")
    for sub, sup in EXTENDS.items():  # drawn from the parent down, with the hollow arrowhead at the parent
        if sub == "dcat:Catalog":  # same row as Resource
            lines.append(f'  {nid[sub]} -> {nid[sup]} [arrowhead=empty, arrowsize=1.2, color="#222222"];')
        else:
            lines.append(f'  {nid[sup]} -> {nid[sub]} [dir=back, arrowtail=empty, arrowsize=1.2, color="#222222", weight=3];')
    for src, prop, dst, note in CHILD_LINKS:
        lab = f"{prop}  [0..*]" + (f"\\n({note})" if note else "")
        upward = (src, dst) == ("dcat:Distribution", "dcat:DataService")
        lines.append(f'  {nid[src]} -> {nid[dst]} [label="{lab}", arrowhead=vee, color="#2f6db5", fontcolor="#2f6db5"'
                     + (", constraint=false" if upward else "") + "];")
    for src, prop, dst, c in assoc:
        lines.append(f'  {nid[src]} -> {nid[dst]} [label="{prop}  [{c}]", arrowhead=vee];')
    rows = [["dcat:Catalog", "dcat:Resource", "foaf:Organization", "vcard:Kind"],
            ["ejp:Guideline", "dcat:DataService", "dcat:Dataset"],
            ["ejp:Biobank", "ejp:PatientRegistry", "dcat:Distribution"],
            ["sio:SIO_001166"]]
    for row in rows:
        lines.append("  { rank=same; " + " ".join(f"{nid[b]};" for b in row) + " }")
        for a, b in zip(row, row[1:]):  # keep the left-to-right order
            lines.append(f"  {nid[a]} -> {nid[b]} [style=invis, weight=0];")
    lines.append("}")
    return "\n".join(lines) + "\n"


def main():
    g = load()
    props, order = collect(g)
    missing = [b for b in BOXES if not props[b] and b not in ("ejp:Guideline",)]
    if missing:
        sys.exit(f"no shape found for {missing}")
    dot = build_dot(props, order)
    OUT.parent.mkdir(exist_ok=True)
    OUT.with_suffix(".dot").write_text(dot)
    subprocess.run(["dot", "-Tsvg", "-o", str(OUT.with_suffix(".svg")), str(OUT.with_suffix(".dot"))], check=True)
    print(f"wrote {OUT.with_suffix('.svg').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
