#!/usr/bin/env python3
"""Build the linked-data version of the Artificial Paradise catalogue.

Reads the CSV tables in data/ and linked-data/revisions.csv, writes RDF to
linked-data/out/, checks it against linked-data/shapes.ttl and runs the SPARQL
queries in linked-data/queries/.

    pip install rdflib pyshacl
    python linked-data/build.py            # build, validate, run queries
    python linked-data/build.py --no-queries

Exit status 1 if the graph breaks a shape (warnings do not fail the build).

Licence: MIT, Szilvia Baráth 2026.
"""
import csv
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, FOAF, OWL, PROV, RDF, RDFS, SKOS, XSD

ROOT = Path(__file__).resolve().parent.parent
LD = ROOT / "linked-data"
OUT = LD / "out"

# Provisional base. Replace with a persistent namespace (w3id.org or similar)
# before the Zenodo release of version 0.2.
BASE = "https://szilvia-barath.github.io/artificial-paradise-catalogue/"
AP = Namespace(BASE + "vocab/")
ID = Namespace(BASE + "id/")

HICO = Namespace("http://purl.org/emmedi/hico/")
CITO = Namespace("http://purl.org/spar/cito/")
CRM = Namespace("http://www.cidoc-crm.org/cidoc-crm/")
AAT = Namespace("http://vocab.getty.edu/aat/")

AAT_HEIGHT = AAT["300055644"]
AAT_WIDTH = AAT["300055647"]
AAT_METRES = AAT["300379098"]

PROGRESS_MD = URIRef(
    "https://github.com/szilvia-barath/artificial-paradise-digital/blob/main/PROGRESS.md"
)

STATUS = {
    "measured": AP["measured"],
    "inferred": AP["inferred"],
    "invented": AP["invented"],
    "omitted": AP["omitted"],
    "not recorded": AP["not-recorded"],
    "not applicable": AP["not-applicable"],
}
VERIFICATION = {
    "unverified": AP["unverified"],
    "by artist": AP["by-artist"],
    "by measurement": AP["by-measurement"],
    "by source check": AP["by-source-check"],
}
BASIS = {"log": AP["basis-log"], "message": AP["basis-message"], "memory": AP["basis-memory"]}
AGENTS = {
    "reconstructor": ID["agent/reconstructor"],
    "artist": ID["agent/artist"],
    "assistant": ID["agent/assistant"],
    "unknown": ID["agent/unknown"],
}

SOURCE_ID = re.compile(r"\bS\d{2}\b")
ROW_ID = re.compile(r"\bap-[wh]\d{2}\b")
PLUS_MINUS = re.compile(r"±\s*([0-9]+(?:\.[0-9]+)?)\s*m\b")


def read(name):
    with open(name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def dec(value):
    try:
        return Decimal(value)
    except (InvalidOperation, TypeError):
        return None


def new_graph():
    g = Graph()
    for prefix, ns in [("ap", AP), ("id", ID), ("hico", HICO), ("cito", CITO), ("crm", CRM),
                       ("aat", AAT), ("prov", PROV), ("dcterms", DCTERMS), ("skos", SKOS),
                       ("foaf", FOAF), ("owl", OWL)]:
        g.bind(prefix, ns)
    return g


def add_agents(g):
    for a in AGENTS.values():
        g.add((a, RDF.type, PROV.Agent))
    g.add((AGENTS["reconstructor"], RDFS.label, Literal("Szilvia Baráth (reconstructor)")))
    g.add((AGENTS["artist"], RDFS.label, Literal("Kristóf Szabó (artist)")))
    g.add((AGENTS["reconstructor"], RDF.type, PROV.Person))
    g.add((AGENTS["reconstructor"], RDF.type, FOAF.Person))
    g.add((AGENTS["reconstructor"], FOAF.name, Literal("Szilvia Baráth")))
    g.add((AGENTS["artist"], RDF.type, PROV.Person))
    g.add((AGENTS["artist"], RDF.type, FOAF.Person))
    g.add((AGENTS["artist"], FOAF.name, Literal("Kristóf Szabó (KristofLab)")))
    g.add((AGENTS["assistant"], RDF.type, PROV.SoftwareAgent))
    g.add((AGENTS["assistant"], RDFS.label, Literal("Claude Code, AI coding assistant (Anthropic)", lang="en")))
    g.add((AGENTS["unknown"], RDF.type, PROV.Agent))
    g.add((AGENTS["unknown"], RDFS.label, Literal("unknown: the catalogue could not establish who decided", lang="en")))


def associate(g, decision, agent, role, basis=None):
    a = BNode()
    g.add((decision, PROV.qualifiedAssociation, a))
    g.add((a, RDF.type, PROV.Association))
    g.add((a, PROV.agent, agent))
    g.add((a, PROV.hadRole, role))
    if basis is not None:
        g.add((a, AP.attributionBasis, basis))
    g.add((decision, PROV.wasAssociatedWith, agent))


def add_works(g):
    for w in read(ROOT / "data/works.csv"):
        s = ID["work/" + w["work_id"]]
        g.add((s, RDF.type, CRM["E22_Human-Made_Object"]))
        g.add((s, DCTERMS.identifier, Literal(w["work_id"])))
        g.add((s, RDFS.label, Literal(w["title"])))
        if w.get("artist"):
            g.add((s, DCTERMS.creator, Literal(w["artist"])))
        if w.get("year_created"):
            g.add((s, DCTERMS.date, Literal(w["year_created"])))
        if w.get("rights_statement"):
            g.add((s, DCTERMS.rights, URIRef(w["rights_statement"])))


def add_sources(g):
    for r in read(ROOT / "data/sources.csv"):
        s = ID["source/" + r["source_id"]]
        g.add((s, RDF.type, CRM["E31_Document"]))
        g.add((s, DCTERMS.identifier, Literal(r["source_id"])))
        g.add((s, RDFS.label, Literal(r["description"])))
        if r.get("type"):
            g.add((s, DCTERMS.type, Literal(r["type"])))
        if r.get("rights_statement", "").startswith("http"):
            g.add((s, DCTERMS.rights, URIRef(r["rights_statement"])))


def add_dimension(g, subject, prop, kind, value, status=None, uncertainty=None):
    v = dec(value)
    if v is None:
        return
    d = BNode()
    g.add((subject, prop, d))
    g.add((d, RDF.type, CRM.E54_Dimension))
    g.add((d, CRM.P2_has_type, kind))
    g.add((d, CRM.P91_has_unit, AAT_METRES))
    g.add((d, CRM.P90_has_value, Literal(v, datatype=XSD.decimal)))
    if status in STATUS:
        g.add((d, AP.valueStatus, STATUS[status]))
    m = PLUS_MINUS.search(uncertainty or "")
    if m:
        u = Decimal(m.group(1))
        g.add((d, CRM.P90a_has_lower_value_limit, Literal(v - u, datatype=XSD.decimal)))
        g.add((d, CRM.P90b_has_upper_value_limit, Literal(v + u, datatype=XSD.decimal)))
    if uncertainty:
        g.add((d, AP.uncertainty, Literal(uncertainty)))


def add_hang(g):
    for h in read(ROOT / "data/hang.csv"):
        p = ID["placement/" + h["hang_id"]]
        g.add((p, RDF.type, AP.Placement))
        g.add((p, RDF.type, HICO.InterpretationAct))
        g.add((p, DCTERMS.identifier, Literal(h["hang_id"])))
        g.add((p, RDFS.label, Literal(f'{h["work_title"]}, {h["part"]}')))
        g.add((p, CRM.P140_assigned_attribute_to, ID["work/" + h["work_id"]]))
        g.add((p, AP.room, Literal(int(h["room"]))))
        for col, prop in [("support", AP.support), ("faces", AP.faces), ("position_basis", AP.basis)]:
            if h.get(col):
                g.add((p, prop, Literal(h[col])))
        for col, prop in [("x_m", AP.xMetres), ("z_m", AP.zMetres)]:
            v = dec(h.get(col))
            if v is not None:
                g.add((p, prop, Literal(v, datatype=XSD.decimal)))
        if h["position_status"] in STATUS:
            g.add((p, AP.positionStatus, STATUS[h["position_status"]]))
            g.add((p, HICO.hasInterpretationType, STATUS[h["position_status"]]))
        if h.get("verification") in VERIFICATION:
            g.add((p, AP.verificationMethod, VERIFICATION[h["verification"]]))
        for sid in sorted(set(SOURCE_ID.findall(h.get("evidence", "")))):
            g.add((p, CITO.citesAsEvidence, ID["source/" + sid]))
        add_dimension(g, p, AP.centreHeight, AAT_HEIGHT, h.get("centre_height_m"),
                      h.get("height_status"), h.get("height_uncertainty"))
        work = ID["work/" + h["work_id"]]
        add_dimension(g, p, CRM.P43_has_dimension, AAT_WIDTH, h.get("width_m"), h.get("size_status"))
        add_dimension(g, p, CRM.P43_has_dimension, AAT_HEIGHT, h.get("height_m"), h.get("size_status"))
        if h.get("note"):
            g.add((p, RDFS.comment, Literal(h["note"], lang="en")))
        g.add((work, DCTERMS.isReferencedBy, p))


def add_decisions(g, revisions):
    for r in read(ROOT / "data/paradata.csv"):
        d = ID["decision/" + r["decision_id"]]
        g.add((d, RDF.type, HICO.InterpretationAct))
        g.add((d, RDF.type, PROV.Activity))
        g.add((d, DCTERMS.identifier, Literal(r["decision_id"])))
        g.add((d, RDFS.label, Literal(r["element"])))
        g.add((d, DCTERMS.description, Literal(r["statement"], lang="en")))
        g.add((d, HICO.hasInterpretationType, STATUS[r["status"]]))
        g.add((d, AP.elementRole, AP[r["element_role"]]))
        if r["evidence_class"]:
            g.add((d, HICO.hasInterpretationCriterion, AP[r["evidence_class"]]))
        for sid in sorted(set(SOURCE_ID.findall(r["source_ids"]))):
            g.add((d, CITO.citesAsEvidence, ID["source/" + sid]))
        for rid in sorted(set(ROW_ID.findall(r["related_ids"]))):
            kind = "work" if rid.startswith("ap-w") else "placement"
            g.add((d, DCTERMS.relation, ID[f"{kind}/{rid}"]))
        u = r["uncertainty"].strip()
        if u and u != "not recorded":
            g.add((d, AP.uncertainty, Literal(u)))
        g.add((d, AP.verificationMethod, VERIFICATION[r["verification"]]))
        g.add((d, AP.logAttribution, Literal(r["log_attribution"] or "not stated")))
        if r["log_ref"]:
            g.add((d, AP.logLocation, Literal(r["log_ref"])))
        if "PROGRESS.md" in r["log_ref"]:
            g.add((d, HICO.isExtractedFrom, PROGRESS_MD))
            associate(g, d, AGENTS["assistant"], AP["log-author"])
        associate(g, d, AGENTS[r["decided_by"]], AP["decider"], BASIS[r["attribution_basis"]])
        if r["verification"] == "by artist":
            associate(g, d, AGENTS["artist"], AP["verifier"])
        if r["note"]:
            g.add((d, RDFS.comment, Literal(r["note"], lang="en")))
        rev = revisions.get(r["decision_id"])
        if rev:
            g.add((d, AP.withdrawnOn, Literal(rev["withdrawn_on"], datatype=XSD.date)))
            if rev["replaced_by"]:
                g.add((d, DCTERMS.isReplacedBy, ID["decision/" + rev["replaced_by"]]))
                g.add((ID["decision/" + rev["replaced_by"]], DCTERMS.replaces, d))


def build():
    revisions = {r["decision_id"]: r for r in read(LD / "revisions.csv") if r["confirmed"] == "yes"}
    g = new_graph()
    ds = ID["dataset/catalogue"]
    g.add((ds, RDF.type, PROV.Entity))
    g.add((ds, DCTERMS.title, Literal("Artificial Paradise: catalogue of the digital reconstruction", lang="en")))
    g.add((ds, DCTERMS.creator, AGENTS["reconstructor"]))
    g.add((ds, DCTERMS.hasVersion, Literal("0.2-draft")))
    add_agents(g)
    add_works(g)
    add_sources(g)
    add_hang(g)
    add_decisions(g, revisions)
    return g


def main():
    OUT.mkdir(exist_ok=True)
    g = build()
    g.serialize(OUT / "catalogue.ttl", format="turtle")
    g.serialize(OUT / "catalogue.jsonld", format="json-ld", auto_compact=True)
    print(f"Graph: {len(g)} triples -> linked-data/out/catalogue.ttl and .jsonld")

    from pyshacl import validate

    vocab = Graph().parse(LD / "vocab.ttl")
    shapes = Graph().parse(LD / "shapes.ttl")
    conforms, report_graph, report = validate(g + vocab, shacl_graph=shapes, inference="none",
                                              allow_warnings=True)
    (OUT / "shacl-report.txt").write_text(report, encoding="utf-8")
    print("SHACL:", "conforms" if conforms else "violations, see linked-data/out/shacl-report.txt")

    if "--no-queries" not in sys.argv:
        full = g + vocab
        lines = ["# Query results", "", "Generated by linked-data/build.py from the current tables.", ""]
        for q in sorted((LD / "queries").glob("*.rq")):
            res = full.query(q.read_text(encoding="utf-8"))
            vars_ = [str(v) for v in res.vars]
            lines += [f"## {q.name}", "", "| " + " | ".join(vars_) + " |",
                      "| " + " | ".join("---" for _ in vars_) + " |"]
            for row in res:
                cells = []
                for v in row:
                    s = "" if v is None else str(v)
                    if s.startswith(BASE):
                        s = s.rsplit("/", 1)[-1]
                    cells.append(s.replace("|", "/").replace("\n", " ")[:160])
                lines.append("| " + " | ".join(cells) + " |")
            lines.append("")
        (OUT / "results.md").write_text("\n".join(lines), encoding="utf-8")
        print("Queries: linked-data/out/results.md")
    sys.exit(0 if conforms else 1)


if __name__ == "__main__":
    main()
