# How to read the tables (version 0.1, 30 November 2026)

These notes replace the draft notes of 12 November 2026. The columns and their allowed values are defined in `datapackage.json`; this file explains what the values mean and where the tables are still incomplete.

## Ids

- Works: `ap-w01` to `ap-w17`, built from each work's number on the room sheet. The digital exhibition's own id is kept in `app_id`.
- Placed things: `ap-h01` to `ap-h20`. A work can have more than one, for example Paradise Factory's installation and its monitor.
- Decisions: `ap-d01` to `ap-d113`. Sources: `S01` to `S37`. Steps: `P01` to `P42`. Tools: `T01` to `T27`. Questions: `Q01` to `Q47`. References: `R01` to `R21`.
- Themes in `references.csv` (`T1` to `T6`) are not tools: tool ids have two digits.

## Coordinates in `hang.csv`

- Metres, in the frame of the digital exhibition (`src/world/layout.js` in artificial-paradise-digital). `x_m` runs from Room 1 towards Room 4, `z_m` runs down the plan, heights are above the floor. The origin is Room 1's north wall, 0.35 m west of its west wall face.
- North, south, east and west are plan directions. On the ground, +x points to bearing 56°, parallel to Damjanich utca, and +z (plan south) to bearing 146°. Until 19 November 2026 the bearing was given as 146° for +x, which was 90° off (paradata ap-d06).
- `faces` is the direction the work looks towards: a work that faces south hangs on a north wall.
- For the two installations on the floor, `x_m` and `z_m` are the anchor point the digital exhibition uses, not a measured centre.

## Status values

| Value | Meaning |
| --- | --- |
| measured | taken from a stated measurement or directly from a primary source. For canvases this is the size listed on the room sheet |
| inferred | worked out from photographs, the panorama, the plan or the room sheet |
| invented | no evidence behind it |
| omitted | it existed in the gallery and was left out |
| not recorded | the log does not say how the value was reached |
| not applicable | the question does not arise (records of method, presentation choices) |

In `paradata.csv` (113 rows): 25 measured, 56 inferred, 17 invented, 4 omitted, 2 not recorded, 9 not applicable.

## Roles

`container` is the building. `exhibition` is what the exhibition put into the gallery that is not a work: the printed sheets. `artwork` is the works and their parts. `presentation` belongs to the digital exhibition only: sound placing, the tour, image effects, how videos are delivered. `record` is a decision about the documentation itself.

## Who decided

`decided_by` is artist (Kristóf Szabó said so), reconstructor (I decided), assistant (the AI coding assistant decided without or against my instruction) or unknown. `attribution_basis` says how that is known: the log, a written message, or my memory. The development log was written by the assistant and credits six decisions to "the owner"; those rows are attributed again in `decided_by`. Counts: 71 reconstructor, 21 artist, 9 assistant, 12 unknown.

## Verification

`unverified`, `by artist` (Kristóf confirmed it), `by measurement`, `by source check` (checked against a file or the code). The works table is verified by the artist (16 November 2026, question Q01).

## Evidence classes

`evidence_class` C1 to C4 follows Binti Musthafa and Jo (2026), https://doi.org/10.23106/dcmi.952627904. It is provisional and a cross-reference only.

## Open points

- Screen sizes: nos 6 and 7 are 0.80 × 0.46 m and no. 17 is 0.94 × 0.53 m, while the artist said the three were the same size. It is not known which is right (ap-d87, Q08).
- The artist's own 16:9 cuts of the two Wiena videos are not in hand (Q09); the digital exhibition crops the 4:3 files itself.
- The two Wiena videos are not on YouTube, so `works.csv` has no address for them.
- Most hanging heights are estimated from the photographs (±0.10 m for paintings; no figure for prints and screens).
- The software versions that made the river textures are not recorded (Q36).
- Not yet in this version: Linked Art JSON-LD, a IIIF manifest, and the Zenodo release.

## Left out of this export

`questions.csv` is an export of a private working table. One quotation from the artist (Q09), the report of a phone call (Q46), a quoted word of his (Q07) and the details of my computer (Q36) are not in it.
