# Manchester Town Hall — Phase 2 Modular Gothic Reconstruction

Phase 2 is a separate procedural architectural edition. Phase 1 and the original
Crazy88 sources remain unchanged. No domain import, upload, merge, commit or push
has been performed.

## Open and inspect

Open **`manchester-town-hall-phase2.blend`** in Blender 4.5. The six architectural
reviews are in `previews/`: `frontage.png`, `entrance.png`, `staircase.png`,
`hall.png`, `aerial.png` and `exterior.png`.

Collections separate the four floors, façade storeys, ceremonial arcades, three
grand stairs, Great Hall, roofs, clock tower, courts, reused kit parts and lights.
Hide `14 Roof` and upper floor/façade/arcade collections for interior inspection.
The aerial preview hides the roof, tower and attic. Each staircase has its own
collection. The Great Hall is kept separate because it rises through the attic
datum; hiding the attic never inserts a floor through it.

`90 MASTER COMPONENT LIBRARY - edit here` is hidden from viewport and renders.
Unhide it to inspect/edit definitions; hide scene collections while inspecting
the overlapping local-origin masters. Do not move master origins to change bay
placement. The separate `gothic-component-library.blend` is an appendable library
of that collection, with the same live components and packed materials.

## Design once, mirror and repeat

`component_library.py` defines pointed profiles, swept mouldings, clustered shafts,
foliate capitals, traceried façade bays, vault/rib bays, pierced balustrades,
dormers, pinnacles, chimneys, hammerbeam trusses and lanterns. The generator adds
parameterised hall ends, tower lancet stages, clock dials and curved stairwell
arcades to this library.

Symmetrical masters contain only their positive-X half and retain a **live Mirror
modifier**. Repeated scene objects share the master's mesh datablock and copy its
modifiers. Editing a shared half-mesh changes every corresponding instance.
Different storey heights are a small number of parameter variants; both 7 m
storeys share the same façade definition. Façade placement and arcade repetition
are calculated arrays of linked copies, with bespoke closures at irregular
corners and tower abutments. No individual manual window placement is required.

`component-library.json` records definitions, symmetry and instance counts. The
Blender master retains these editable relationships. The DarkRide export
evaluates and combines **copies** into manageable sections by floor, façade edge
and architectural function. Export never applies modifiers to the master parts.

The Buckingham Palace full photograph and window crop were available and
inspected. They informed the half-bay/mirror/repeat workflow, not the stylistic
details. Waterhouse's Albert Square elevation informed grouped pointed windows,
strong horizontal mouldings, roof dormers and the centred tower. The clock-stage
drawing informed dials, belfry lancets, corner pinnacles and the banded spire.
The stair engraving informed sweeping stone flights, pierced balustrades and
surrounding clustered Gothic arcades. Aurora's curved-shell, repeated-rib and
material/lighting techniques informed the construction method.

## Architectural changes

- Three repeated façade storey variants provide genuine pointed apertures,
  twin lancets, mullions, quatrefoils, nested stone mouldings, clustered shafts,
  foliate capitals, sills and string courses. Fine diamond leading is a packed
  image texture; major tracery remains geometry.
- The ground-floor ceremonial route has pointed barrel webs, transverse and
  diagonal ribs, granite/stone clusters, carved door surrounds, encaustic paving
  and bronze lanterns. The same bay system extends to the first and second
  storeys where headroom permits. The attic retains its lower roof-space scale.
- Curved grand stairs replace the rectangular doglegs at the same historic core
  centres. They have continuous helical soffits and handrails, repeated pierced
  panels, circular gallery guards, broad landings and surrounding Gothic arcades.
- The Great Hall has tall traceried bays, clustered piers, timber hammerbeam
  arches and connected spandrel members, chandeliers, oak panelling/parquet and
  rose-window ceremonial ends.
- Roof geometry uses intersected inset rings and **planar** pitches, with exact
  common ridges and hips. Courtyard/hall cuts are explicit. Low central lead
  roofs meet the inner eaves; the Great Hall has its own gable. Dormers, chimneys,
  parapets, ridge caps and pinnacles repeat from shared definitions.
- The 85 m clock tower has true lancet openings in its lower stages, four static
  clock dials with Roman numerals and hands, louvred belfry openings, corner
  buttresses/pinnacles and an octagonal, banded spire with gabled openings.

This remains a historically informed reconstruction, not a survey model.
Upper-floor partitions remain Phase 1 interpretations. The Great Hall rose ends,
hammerbeam arrangement, specific tracery patterns, decorative foliage and exact
stair curvature are design interpretations, not details claimed to be measured
from the supplied drawings. The ground engraving establishes stair locations and
visual language, not a surveyed flight schedule. The service roof arrangement
uses simplified low lead roofs between the main pitched ranges.

## Footprint, coordinates, floors and stairs

Phase 1's calibrated irregular footprint, three court traces, 97 room references,
main circulation and four walking elevations **0, 5, 12 and 19 m** are retained.
The original scale calibration and approximately ±3% dimensional uncertainty are
unchanged; see Phase 1 BUILD.md and this version's `layout.json`.

DarkRide coordinates map to Blender as **(X,Y,Z) → (X,−Z,Y)**. Both use metres.
There is no global relocation or rescaling. Ground walking surfaces remain at
DarkRide Y=0 / Blender Z=0. The tower's highest finial is at 85 m.

Arrival suggestion: **DarkRide X=-0.0083, Y=1.7, Z=-60.7260**, facing positive Z.
Blender equivalent: X=-0.0083, Y=60.7260, Z=1.7. Actual avatar root/eye offset
must be checked in the viewer.

The three core centres remain:

| Core | DarkRide X | DarkRide Z |
| --- | ---: | ---: |
| Princess | -20.6525 | -28.5190 |
| Lloyd | 25.3480 | -28.5190 |
| Cooper | 7.3966 | 36.5548 |

The documented improvement is replacing the old rectangular openings with aligned
**4.18 m-radius circular openings**. Curved treads run between radii 1.95 and
3.95 m, giving 2 m width. Each storey circuit has two 150-degree rising flights,
a 30-degree half landing and a 30-degree full-floor landing. Full landings extend
to radius 4.7 m to meet the surrounding floor. Cooper's entry sector faces the
rear range, away from its court.

The 5 m rise uses 34 × 147.06 mm risers; each 7 m rise uses 40 × 175 mm risers.
At a walking radius of 2.55 m, goings are about 393 and 334 mm respectively.
All four storeys use the same shaft centres, with the hall upper void excluded
from the attic. Stair arrays, individual tread samples, half landings, proxy IDs,
roof patches and deliberate arcade omissions are recorded in `layout.json`.

Arcade bays are omitted where they would put a pier in a stair shaft or an
existing room doorway. These are documented interruptions at circulation
junctions; the room layout and its entrance locations are retained.

## Materials and collision

Buff/light stone, darker sandstone, polished granite, oak, slate, lead roofing,
brass, iron, tinted glazing and encaustic colours form a restrained shared palette.
Tileable stone, timber, slate and leaded-glass images are generated locally,
packed in the `.blend`, and embedded in FBX. There are no downloaded materials
or new remote dependencies. Fine leading is baked; silhouettes, openings,
tracery, ribs, balustrades and clock geometry are meshes.

The DarkRide JSON is a complete standalone scene plus its local `models/` assets.
Original Crazy88 columns/pilasters are appended without changing their source
files and included in the bundled export. All rendered models are new Phase 2
FBXs, avoiding a mixture of local and live scene dependencies.

Walking collision uses invisible **native static Boxes** for floor bands, walls,
glass barriers, columns, stair landings, tread slices and guards. Four radial
slices approximate each curved tread. These overlap slightly to prevent thin
gaps while preserving consistent walking heights. No full convex hull blocks a
court, doorway, arch or circular stairwell. Decorative models are collisionless.
The attic's existing solid ceiling provides an upper barrier; roofs and the
upper tower are architectural visuals, not additional walkable tour routes.

Offline geometry checks cast upward rays above multiple walking lines across
the stairs, check court-to-sky rays and check the hall through the attic datum.
Navigation floods the native collision-free floors at 0.5 m resolution, using a
1.8 m body and 0.22 m obstacle padding. These are conservative offline tests,
not DarkRide avatar physics certification.

## Reproduce and validate

From the repository root with Blender 4.5 available:

```bash
blender --background --factory-startup --python-exit-code 1 --python scenes/manchester-town-hall-phase2/generate_phase2.py
python3 scenes/manchester-town-hall-phase2/validate.py
python3 scenes/manchester-town-hall-phase2/regression.py
blender --background --factory-startup --python-exit-code 1 --python scenes/manchester-town-hall-phase2/review_blender.py -- --roundtrip
```

For generation without rendering, append `-- --no-render` to the generator.
For rerendering the saved master without rebuilding/exporting:

```bash
blender --background --factory-startup --python-exit-code 1 --python scenes/manchester-town-hall-phase2/review_blender.py -- --render all
```

`--render entrance`, `--render staircase` or a comma-separated list selects
individual views. The saved master and DarkRide JSON are not modified by review.

Reports:

- `validation.json`: schema, IDs, datums, asset hashes/URLs, navigation, source
  preservation, roof/hall/court checks and explicit performance budgets.
- `geometry-validation.json`: geometric headroom rays, sky rays and placement bounds.
- `model-manifest.json`: every FBX hash, dimensions, material set, triangles,
  download bytes and generation-input hashes.
- `fbx-roundtrip-validation.json`: reimported FBX dimensions and triangle checks.
- `blender-validation.json`: reopened master, live Mirror modifiers, linked data,
  packed images, collections and unchanged output hashes.
- `regression-results.json`: negative tests rejecting duplicate IDs, removed
  tread proxies, blocked room doors and unresolved model URLs.
- `protected-sources.json`: hashes of 428 pre-existing files, including all of Phase 1.

The offline budget is at most 3.2 million exported triangles, 160 Model chunks
and 8,500 total entities. Exact final counts and bytes are in the manifests and
validation report. These are authoring budgets, not measured viewer frame rates.
The first detailed export was 6.2 million triangles; smaller moulding sections,
baked fine leading, lighter pierced panels and removal of duplicate column/tile
geometry reduced the cost while retaining the architectural silhouettes.

## Import and in-world checks still required

No domain has been touched. The default model URLs are absolute Linux-local
`file:///home/dangr/ROBOTDOLLY-Crazy88/scenes/manchester-town-hall-phase2/models/...`.
The importing client must have access to these files and permit local URLs.
The JSON does not embed the FBXs themselves.

Use `rebase_urls.py` to write a **new** scene copy for a client-readable models
directory; it never uploads anything or changes the source scene:

```bash
python3 scenes/manchester-town-hall-phase2/rebase_urls.py --root 'file://///wsl.localhost/Ubuntu-24.04/home/dangr/ROBOTDOLLY-Crazy88/scenes/manchester-town-hall-phase2/models' --output scenes/manchester-town-hall-phase2/manchester-town-hall-phase2-windows-v139.json
```

A later approved hosted URL can be substituted in the same way. The Windows UNC
example assumes that client can read this WSL share. Do not import until model
URLs resolve: invisible collision proxies can load even when visuals do not.

In a specifically approved disposable empty domain, test model loading and
embedded images, materials and UVs, avatar arrival offsets, every stair in both
directions and at inside/outside walking lines, landing seams, guard collisions,
room doors, attic routes, hall volume, light exposure, culling, FPS and physics
load. Blender renders and FBX round trips establish offline behavior only.
