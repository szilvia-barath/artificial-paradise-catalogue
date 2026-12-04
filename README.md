# Artificial Paradise: catalogue

This is the catalogue of my digital reconstruction of Kristóf Szabó's (KristofLab) exhibition *Artificial Paradise* at MAMŰ Gallery, Budapest (10-31 January 2025). The digital exhibition itself is at https://artificial-paradise.netlify.app/ and its code is in [artificial-paradise-digital](https://github.com/szilvia-barath/artificial-paradise-digital).

The catalogue records the 17 works, where each one hung, the sources I used, and every decision of the reconstruction: what was measured, what was inferred and what was invented, who decided it and how it was checked. It follows the London Charter and the Seville Principles.

Version 0.1, released on Zenodo on 30 November 2026: https://doi.org/10.5281/zenodo.24669267

## What is in it

| File | Rows | One row is |
| --- | --- | --- |
| `data/works.csv` | 17 | a work in the exhibition |
| `data/hang.csv` | 20 | a placed thing: a work on a wall, an installation on the floor, or a part of an installation |
| `data/sources.csv` | 37 | a source or a group of sources. The sources themselves are not published |
| `data/paradata.csv` | 113 | a decision of the reconstruction |
| `data/process.csv` | 42 | a technical step: what was done, with which tools, from which sources |
| `data/tools.csv` | 27 | a program, library, service or device used |
| `data/questions.csv` | 47 | a question put to the artist or to me, with its answer |
| `data/references.csv` | 21 | a person, place, organisation or text named in the exhibition's texts |
| `datapackage.json` | | the columns, the allowed values and the licence of each table |
| `DATA-NOTES.md` | | how to read the tables |

The working copies are Google Sheets. These files are exports of them, made on 30 November 2026. In the exported questions, one quotation from the artist, the report of a phone call and the details of my computer are left out.

## Checking the files

`python scripts/check.py` checks every table against `datapackage.json`: allowed values, ids, links between the tables, number formats and UTF-8. `python scripts/check.py --release` also stops on empty attribution cells and on `[confirm]` notes. It needs Python 3.8 or later and nothing else. The same schema can be checked with [Frictionless](https://framework.frictionlessdata.io/): `frictionless validate datapackage.json`.

## Linked data (draft)

`linked-data/` turns the tables into RDF (HiCO, PROV-O, CiTO, CIDOC CRM), checks the result with SHACL shapes and answers eight questions with SPARQL: who decided what, which decisions were withdrawn, which heights have a range. See `linked-data/MAPPING.md`. This part is a draft for version 0.2 and is not in version 0.1.

## Licences

Metadata (works, hang, sources, tools, references): CC0 1.0. Paradata, process, questions and these notes: CC BY 4.0. The scripts: MIT. The vocabulary, shapes and queries: CC BY 4.0. The artworks, photographs, videos and texts are In Copyright and are not in this repository. See `LICENSE`.

## Limits

The development log the paradata comes from was written by an AI coding assistant (Claude Code) under my direction, and it often does not say who decided. Where I could not establish it, the tables say "unknown". Most values are inferred from photographs; the uncertainty is given where it is known. The open points are listed in `DATA-NOTES.md`.

Szilvia Baráth, 2026
