# jykTools
Maya Rigging Tools

Python tools for character rigging in Autodesk Maya, written over several years of production work as a Creature TD.

These are personal code samples, developed outside of and not covered by any studio NDA.

## What's inside

| Module | What it does |
| --- | --- |
| `jykTools/maya/jykMath.py` | Point, vector, matrix and rotation classes that accept Maya nodes, API objects or plain lists, plus helpers for face normals, midpoints and barycentric coordinates. |
| `jykTools/maya/tools/barycentric.py` | Maps vertices of a target mesh onto one or more source meshes using closest points and barycentric coordinates (with optional mirroring), vectorised with NumPy. Also includes plane–line intersection. |
| `jykTools/maya/tools/geometry.py` | Mesh and component utilities: building and parsing component paths, finding vertex islands, edge intersections, detecting a mesh's middle edge loop, follicle constraints and closest-point lookups. |
| `jykTools/maya/tools/shapes.py` | Finding original (pre-deformation) shapes and moving shape nodes between transforms. |
| `jykTools/maya/tools/jykTriangleIntersection.py` | Finds intersecting faces between two meshes, or self intersections within one mesh, using Moller's triangle-triangle test. Optional kd-tree search for dense meshes. |
| `jykTools/maya/tools/jykRayTriangleIntersection.py` | Line segment and triangle intersection (Moller-Trumbore), used by the self intersection check. |
| `jykTools/maya/tools/deformers.py` | Querying and reordering the deformer stack on a mesh, and setting up a wrap deformer. |
| `jykTools/maya/api/apiUtils.py` | Conversion helpers between node names, Maya API 1.0 / 2.0 objects and NumPy arrays. |
| `jykTools/maya/plugins/uSkinWeights.py` | A custom Maya command (`MPxCommand`) for setting skin cluster weights in bulk, with undo support. |
| `jykTools/maya/common.py`, `plugins/pluginUtils.py` | Small shared helpers. |

## Usage

Requires Maya with Python 3 (Maya 2022 or later) and NumPy. Put the folder containing `jykTools` on your `PYTHONPATH`, then in Maya's script editor:

```python
from jykTools.maya.tools import geometry, deformers
from jykTools.maya import jykMath

list(deformers.getDeformersFromShape('body_geoShape', bDeformerNamesOnly=True))
```

To use `uSkinWeights`, load `jykTools/maya/plugins/uSkinWeights.py` through Maya's Plug-in Manager.

### External plugins

Two functions rely on compiled plugins that are not included in this repository. Both are loaded by name from `MAYA_PLUG_IN_PATH`:

- `barycentric.getVertexCoordinates()` uses the `closestPoints` command plugin.
- `deformers.setupKdWrap()` uses the `kdWrap` deformer plugin.

## License

See [LICENSE](LICENSE).
