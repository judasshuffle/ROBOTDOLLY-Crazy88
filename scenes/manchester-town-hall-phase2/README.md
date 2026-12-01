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
