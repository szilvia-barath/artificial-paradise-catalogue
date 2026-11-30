# From the tables to linked data (draft 0.2)

`python linked-data/build.py` reads the CSV tables in `data/` and writes the catalogue as RDF: `out/catalogue.ttl` and `out/catalogue.jsonld`. It then checks the graph against `shapes.ttl` (SHACL) and runs the queries in `queries/`, writing the answers to `out/results.md`. It stops with an error if a shape is broken. It needs `rdflib` and `pyshacl` (`pip install -r linked-data/requirements.txt`).

The CSV tables stay the record. The RDF is made from them and is never edited by hand.

## Vocabularies

| Prefix | Used for |
|---|---|
| HiCO | each decision and each placement is an interpretation act: its status is the interpretation type, its evidence class is the criterion |
| PROV-O | who took part in a decision, in which role, and how we know |
| CiTO | the sources a decision cites as evidence |
| CIDOC CRM | works (E22), sources (E31), placements as attribute assignments (E13), dimensions with value, unit and limits (E54, P90, P90a, P90b, P91) |
| Dublin Core terms | ids, statements, dates, rights, revisions (isReplacedBy, replaces) |
| SKOS | the local value lists in `vocab.ttl` |
| Getty AAT | height, width, metres |

Local terms (prefix `ap:`) are in `vocab.ttl`. A local term is used only where none of the above has one.

## Who decided: three roles

Each decision has one **decider**. The decider can be the reconstructor (me), the artist, the coding assistant or "unknown". Each decider link says how we know (`ap:attributionBasis`): from the log, from a message, or from memory.

The coding assistant also has the role **log author** on every decision taken from PROGRESS.md, because it wrote the log. Being the log author is not the same as deciding.

Where the artist checked a decision, he has the role **verifier**.

The log's own wording ("the owner", "not stated") is kept as `ap:logAttribution`, so a reader can see where the catalogue corrects the log (query 03).

## Columns

### paradata.csv: one decision

| Column | Becomes |
|---|---|
| decision_id | `dcterms:identifier`; IRI `id/decision/ap-dNN` |
| element | `rdfs:label` |
| element_role | `ap:elementRole` (container, exhibition, artwork, presentation, record) |
| statement | `dcterms:description` |
| status | `hico:hasInterpretationType` (measured, inferred, invented, omitted, not recorded, not applicable) |
| uncertainty | `ap:uncertainty`, kept as text |
| evidence_class | `hico:hasInterpretationCriterion` (C1 to C4, after Binti Musthafa and Jo 2026) |
| source_ids | `cito:citesAsEvidence` to each source |
| related_ids | `dcterms:relation` to each work or placement |
| log_attribution | `ap:logAttribution` |
| decided_by, attribution_basis | a `prov:qualifiedAssociation` with role `ap:decider` and `ap:attributionBasis` |
| verification | `ap:verificationMethod`; "by artist" also adds a verifier association |
| log_ref | `ap:logLocation`; if it names PROGRESS.md, also `hico:isExtractedFrom` the log and a log-author association |

### hang.csv: one placement of a work

| Column | Becomes |
|---|---|
| hang_id | `dcterms:identifier`; IRI `id/placement/ap-hNN`; class `ap:Placement` (a CRM E13) |
| work_id | `crm:P140_assigned_attribute_to` the work |
| room, support, faces, position_basis | `ap:room`, `ap:support`, `ap:faces`, `ap:basis` |
| x_m, z_m | `ap:xMetres`, `ap:zMetres` |
| position_status | `ap:positionStatus` and `hico:hasInterpretationType` |
| centre_height_m, height_status, height_uncertainty | `ap:centreHeight`, an E54 dimension; "±0.10 m" gives P90a and P90b |
| width_m, height_m, size_status | `crm:P43_has_dimension`, two E54 dimensions |

### works.csv and sources.csv

Works become E22 with id, title, year and rights statement. Sources become E31 with id, description, type and rights statement. The other columns are not mapped yet.

### revisions.csv

A small table made for the linked data. It lists withdrawn decisions, the date and the decision that replaced them. Only rows marked `confirmed = yes` are used. The rows marked `check` are guesses from the statements and need my review.

## Certainty

`vocab.ttl` has an empty scheme, `ap:certainty-scale`, and a property `ap:certaintyGrade`. They are placeholders for a graded certainty after Foschi, Fallavollita and Apollonio (2024). No decision has a grade yet.

## Still to check

- The AAT ids 300055644 (height), 300055647 (width) and 300379098 (metres).
- Whether P90a and P90b are the right way to give a ± range, or whether the range belongs on the attribute assignment.
- The base IRI `https://szilvia-barath.github.io/artificial-paradise-catalogue/` is provisional. It does not resolve yet.
- The evidence classes C1 to C4 are provisional.
