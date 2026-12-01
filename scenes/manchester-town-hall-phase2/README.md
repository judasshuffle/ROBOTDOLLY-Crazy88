# Manchester Town Hall asset pack

Custom Gothic reconstruction of Manchester Town Hall, built with the Crazy88
procedural architecture workflow. Copyright and reuse terms are in the repository
root LICENSE.md. Publishing these files does not grant a new reuse licence.

The pack contains 113 original FBX chunks and eight tileable textures. The FBXs
embed their textures. `models/roof-surfaces-fixed.glb` is the corrected roof
already used in the live Darkride building; use it instead of roof-surfaces.fbx.
The corrected roof GLB embeds its buffers and textures. Geometry and model sizes
were preserved during hosting migration. `hosted-assets.json` records byte counts
and SHA-256 hashes; `model-manifest.json` describes the original export.

The live building also uses native Darkride collision and detail primitives.
This asset pack alone is not a complete placement export. Domain coordinates,
entity IDs, server snapshots and user deployment metadata are not published here.
The generator and layout files are authoring references; some references point
to the original workshop structure described in BUILD.md.

Tower repair v2 adds opaque, double-sided GLB variants for the lower lancet shaft
and the belfry frames. Their vertex positions and dimensions match the original
FBXs; normals and explicit PBR materials are used to avoid the inconsistent lower
tower appearance. Existing clocks and clock-stage stone are unchanged.
`tower-belfry-infill-v2.glb` adds the previously absent stone between the belfry
windows, with real arched openings. Its local centre is at authoring elevation
57 metres (tower centre in plan), dimensions 9.3 × 9.64 × 9.3 metres in Y-up.
`tower-repair-v2.json` records the asset hashes and geometry checks.

The live lower shaft also uses the explicit stone, trim and stained-glass
materials in `tower-finish-materials.json`. Apply each to its corresponding
`MTH / stone`, `MTH / light` or `MTH / glass` slot with higher material priority.
These use ordinary non-metallic stone and glass and direct GitHub texture links;
the original FBX interpretation incorrectly gives these surfaces metallic values.
The existing clock-stage and clock-face materials are intentionally retained.
