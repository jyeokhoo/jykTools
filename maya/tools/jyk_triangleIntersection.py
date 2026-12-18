# Python implementation of Tomas Moller's triangle-triangle intersection algorithm
# for intersections between objects.
# Python implementation of the Moller Trumbore ray-triangle intersection for
# self intersections of polygons sharing a vertex.
#
# Requires Python 3 (Maya 2022+).


# --------- ESSENTIAL NOTES  -------------- #

# YOU WILL NEED the numpy library installed for Maya's Python.
# www.numpy.org


# ---------- USAGE ------------------------ #

# Make sure jyk_triangleIntersection.py and RayTriangleIntersection.py are
# in your scripts directory (or on your PYTHONPATH).
#
# Triangle positions are read in world space, so transforms do NOT need
# to be frozen.

# --  For intersections between objects: -- #
#
# Select two meshes, then run:
#
#    import jyk_triangleIntersection as jti
#    jti.mollerIntersect()
#
# or pass the meshes in directly:
#
#    jti.mollerIntersect('pSphere1', 'pCube1')
#
# The faces of the first mesh that intersect the second mesh are selected.

# -- For self intersections: -------------- #
#
# Select a mesh, then run:
#
#    import jyk_triangleIntersection as jti
#    jti.mollerSelfIntersect()
#
# or:
#
#    jti.mollerSelfIntersect('pSphere1')

import math

import numpy
import maya.cmds as mc
import maya.OpenMaya as om
import RayTriangleIntersection as rti

EPSILON = 10e-8


# ---------- DEBUG HELPERS ---------------- #

def rayTriangleIntersection():
    # Debug helper: select 3 locators for the triangle, then 2 locators
    # for the segment start and end.
    sl = mc.ls(os=True)
    pts = [numpy.array(mc.xform(s, q=True, t=True, ws=True)) for s in sl[:5]]
    vert0, vert1, vert2, orig, end = pts
    return rti.rayTriangleIntersection(orig, end, vert0, vert1, vert2)


def initialise_from_locators():
    # Debug helper: select 6 locators, 3 per triangle.
    sl = mc.ls(sl=True)
    pts = [numpy.array(mc.xform(s, q=True, t=True, ws=True)) for s in sl[:6]]
    return [pts[0:3], pts[3:6]]


def drawLoc(p):
    loc = mc.spaceLocator()[0]
    mc.setAttr(loc + '.tx', p[0])
    mc.setAttr(loc + '.ty', p[1])
    mc.setAttr(loc + '.tz', p[2])
    return loc


def drawTriangle(tri):
    for p in tri:
        drawLoc(p)


# ---------- VECTOR HELPERS --------------- #

def pyCross(a, b):
    # .. because numpy.cross is slow for single 3-vectors
    x = (a[1] * b[2]) - (a[2] * b[1])
    y = (a[2] * b[0]) - (a[0] * b[2])
    z = (a[0] * b[1]) - (a[1] * b[0])
    return numpy.array([x, y, z])


def distSquared(a, b):
    x = (a[0] - b[0]) ** 2
    y = (a[1] - b[1]) ** 2
    z = (a[2] - b[2]) ** 2
    return x + y + z


def centerPoint(triangle):
    total = numpy.add(triangle[0], triangle[1])
    total = numpy.add(total, triangle[2])
    return total / 3.0


# ---------- TRIANGLE-TRIANGLE TEST ------- #

def _plane_distances(plane_tri, other_tri):
    # signed distances from the vertices of other_tri to the plane of plane_tri
    n = pyCross(numpy.subtract(plane_tri[1], plane_tri[0]),
                numpy.subtract(plane_tri[2], plane_tri[0]))
    d = -numpy.dot(n, plane_tri[0])
    dists = [numpy.dot(n, v) + d for v in other_tri]
    # snap tiny distances to zero, for robustness (as in Moller's code)
    dists = [0.0 if abs(x) < EPSILON else x for x in dists]
    return n, dists


def signed_dist_check(triangles):
    # Returns:
    #   [0]                    - no intersection
    #   [2]                    - coplanar intersection
    #   [1, [dists1, dists2]]  - possible intersection, run the interval test

    p2_n, distances_tri1 = _plane_distances(triangles[1], triangles[0])

    if distances_tri1[0] * distances_tri1[1] > 0 and distances_tri1[0] * distances_tri1[2] > 0:
        return [0]

    if distances_tri1[0] == 0 and distances_tri1[1] == 0 and distances_tri1[2] == 0:
        if coplanar_tri_tri(p2_n, triangles[0], triangles[1]):
            return [2]
        return [0]

    # run same test on the other triangle
    p1_n, distances_tri2 = _plane_distances(triangles[0], triangles[1])

    if distances_tri2[0] * distances_tri2[1] > 0 and distances_tri2[0] * distances_tri2[2] > 0:
        return [0]

    if distances_tri2[0] == 0 and distances_tri2[1] == 0 and distances_tri2[2] == 0:
        if coplanar_tri_tri(p1_n, triangles[1], triangles[0]):
            return [2]
        return [0]

    return [1, [distances_tri1, distances_tri2]]


def coplanar_tri_tri(normal, tri1_pts, tri2_pts):
    # Triangle intersection test for coplanar triangles.

    # Project onto the axis-aligned plane that maximises the area of the
    # triangles, and compute the indices i0, i1 of that plane.
    abs_n = [math.fabs(normal[0]), math.fabs(normal[1]), math.fabs(normal[2])]

    if abs_n[0] > abs_n[1]:
        if abs_n[0] > abs_n[2]:
            index0, index1 = 1, 2      # abs_n[0] is greatest
        else:
            index0, index1 = 0, 1      # abs_n[2] is greatest
    else:
        if abs_n[2] > abs_n[1]:
            index0, index1 = 0, 1      # abs_n[2] is greatest
        else:
            index0, index1 = 0, 2      # abs_n[1] is greatest

    # test all edges of triangle 1 against the edges of triangle 2
    if edge_against_tri_edges(tri1_pts[0], tri1_pts[1], tri2_pts, index0, index1):
        return 1
    if edge_against_tri_edges(tri1_pts[1], tri1_pts[2], tri2_pts, index0, index1):
        return 1
    if edge_against_tri_edges(tri1_pts[2], tri1_pts[0], tri2_pts, index0, index1):
        return 1

    # finally, test if either triangle is totally contained in the other
    if point_in_tri(tri1_pts[0], tri2_pts, index0, index1):
        return 1
    if point_in_tri(tri2_pts[0], tri1_pts, index0, index1):
        return 1

    return 0


def edge_edge_test(v_0, p_0, p_1, a_x, a_y, i0, i1):
    # Franklin Antonio's edge-edge test, as used by Moller.
    b_x = p_0[i0] - p_1[i0]
    b_y = p_0[i1] - p_1[i1]

    c_x = v_0[i0] - p_0[i0]
    c_y = v_0[i1] - p_0[i1]

    f = a_y * b_x - a_x * b_y
    d = b_y * c_x - b_x * c_y

    if (f > 0 and 0 <= d <= f) or (f < 0 and f <= d <= 0):
        e = a_x * c_y - a_y * c_x
        if f > 0:
            if 0 <= e <= f:
                return 1
        else:
            if f <= e <= 0:
                return 1

    return 0


def edge_against_tri_edges(p_0, p_1, tri_pts, i0, i1):
    a_x = p_1[i0] - p_0[i0]
    a_y = p_1[i1] - p_0[i1]

    if edge_edge_test(p_0, tri_pts[0], tri_pts[1], a_x, a_y, i0, i1):
        return 1
    if edge_edge_test(p_0, tri_pts[1], tri_pts[2], a_x, a_y, i0, i1):
        return 1
    if edge_edge_test(p_0, tri_pts[2], tri_pts[0], a_x, a_y, i0, i1):
        return 1

    return 0


def point_in_tri(v_0, tri_pts, i0, i1):
    # is point v_0 (projected to i0, i1) inside the projected triangle?
    signs = list()
    for a, b in ((0, 1), (1, 2), (2, 0)):
        p_a = tri_pts[a]
        p_b = tri_pts[b]
        aa = p_b[i1] - p_a[i1]
        bb = -(p_b[i0] - p_a[i0])
        cc = -aa * p_a[i0] - bb * p_a[i1]
        signs.append(aa * v_0[i0] + bb * v_0[i1] + cc)

    if signs[0] * signs[1] > 0.0 and signs[0] * signs[2] > 0.0:
        return 1
    return 0


def _isect(proj_lone, proj_other, d_lone, d_other):
    # where the edge from the lone vertex to another vertex crosses the plane
    return proj_lone + (proj_other - proj_lone) * d_lone / (d_lone - d_other)


def compute_interval(projs, d):
    # Returns the (unsorted) interval where the triangle crosses the line of
    # intersection of the two planes, or None if the triangle is coplanar.
    # This follows Moller's COMPUTE_INTERVALS, and handles vertices lying
    # exactly on the other plane.
    d0d1 = d[0] * d[1]
    d0d2 = d[0] * d[2]

    if d0d1 > 0:
        lone, a, b = 2, 0, 1        # vertices 0 and 1 on same side, 2 is alone
    elif d0d2 > 0:
        lone, a, b = 1, 0, 2
    elif d[1] * d[2] > 0 or d[0] != 0:
        lone, a, b = 0, 1, 2
    elif d[1] != 0:
        lone, a, b = 1, 0, 2
    elif d[2] != 0:
        lone, a, b = 2, 0, 1
    else:
        return None

    t_a = _isect(projs[lone], projs[a], d[lone], d[a])
    t_b = _isect(projs[lone], projs[b], d[lone], d[b])
    return t_a, t_b


def interval_test(triangles, distances):
    p1_0, p1_1, p1_2 = triangles[0]
    p2_0, p2_1, p2_2 = triangles[1]

    p1_n = pyCross(numpy.subtract(p1_1, p1_0), numpy.subtract(p1_2, p1_0))
    p2_n = pyCross(numpy.subtract(p2_1, p2_0), numpy.subtract(p2_2, p2_0))

    # L = O + tD where D = N1 x N2 is the direction of the line of intersection
    D = pyCross(p1_n, p2_n)
    D_length = numpy.linalg.norm(D)
    if D_length < EPSILON:
        return 0
    D = D / D_length

    # project the triangle vertices onto the line of intersection
    tri1_projs = [numpy.dot(D, p) for p in triangles[0]]
    tri2_projs = [numpy.dot(D, p) for p in triangles[1]]

    interval_1 = compute_interval(tri1_projs, distances[0])
    interval_2 = compute_interval(tri2_projs, distances[1])

    if interval_1 is None or interval_2 is None:
        # should already have been caught as coplanar
        return coplanar_tri_tri(p1_n, triangles[0], triangles[1])

    tri1_smallest, tri1_largest = sorted(interval_1)
    tri2_smallest, tri2_largest = sorted(interval_2)

    if tri1_largest < tri2_smallest:
        return 0
    if tri2_largest < tri1_smallest:
        return 0

    return 1


def test_intersection(triangles):
    # Go through a process of ruling out potential intersections.
    res = signed_dist_check(triangles)

    if res[0] == 2:
        return 1

    if not res[0]:
        return 0

    # passed the basic signed distance check, we must investigate further
    if not interval_test(triangles, res[1]):
        return 0

    return 1


# ---------- BOUNDING BOXES --------------- #

def compute_tri_boundingbox(pts):
    # Compute and return the bounding box for a triangle
    #
    # Accepts:
    #   pts - a list of 3 points
    #
    # Returns:
    #   bb - MBoundingBox object
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    zs = [p[2] for p in pts]

    p1 = om.MPoint(min(xs), min(ys), min(zs))
    p2 = om.MPoint(max(xs), max(ys), max(zs))

    return om.MBoundingBox(p1, p2)


def compute_mesh_boundingbox(triangles):
    # triangles - list of [faceIndex, [p0, p1, p2], ...]
    bb = om.MBoundingBox()
    for tri in triangles:
        for p in tri[1]:
            bb.expand(om.MPoint(p[0], p[1], p[2]))
    return bb


# ---------- MESH HELPERS ----------------- #

def _get_dag_path(mesh):
    sel = om.MSelectionList()
    sel.add(mesh)
    dag = om.MDagPath()
    sel.getDagPath(0, dag)
    return dag


def get_mesh_triangles(mesh_dagPath):
    # Returns a list of [faceIndex, [p0, p1, p2], [v0, v1, v2], 0]
    # with points as world space numpy arrays.
    mesh_iter = om.MItMeshPolygon(mesh_dagPath)
    triangles = list()

    numTrianglesUtil = om.MScriptUtil()
    numTrianglesPtr = numTrianglesUtil.asIntPtr()

    while not mesh_iter.isDone():
        if mesh_iter.hasValidTriangulation():
            mesh_iter.numTriangles(numTrianglesPtr)
            numTriangles = numTrianglesUtil.getInt(numTrianglesPtr)

            for i in range(numTriangles):
                triPts = om.MPointArray()
                vertexIndices = om.MIntArray()
                mesh_iter.getTriangle(i, triPts, vertexIndices, om.MSpace.kWorld)

                pts = [numpy.array([triPts[j].x, triPts[j].y, triPts[j].z]) for j in range(3)]
                verts = [vertexIndices[j] for j in range(3)]
                triangles.append([mesh_iter.index(), pts, verts, 0])

        mesh_iter.next()

    return triangles


def _select_faces(mesh_dagPath, face_indices):
    intArray = om.MIntArray()
    for f in sorted(set(face_indices)):
        intArray.append(f)

    faces = om.MFnSingleIndexedComponent()
    components = faces.create(om.MFn.kMeshPolygonComponent)
    faces.addElements(intArray)

    activeSelect = om.MSelectionList()
    activeSelect.add(mesh_dagPath, components)
    om.MGlobal.setActiveSelectionList(activeSelect)


# ---------- MESH VS MESH ----------------- #

def select_intersecting_vertices(mesh_01, mesh_02):
    #
    # Will select the faces of the mesh selected first that are
    # deemed to be intersecting any face of the mesh selected second.
    #
    # Accepts:
    # - mesh_01, mesh_02  MDagPath objects to run algorithm on
    #
    # Returns:
    # - list of intersecting face indices on mesh_01

    mesh_01_triangles = get_mesh_triangles(mesh_01)
    mesh_02_triangles = get_mesh_triangles(mesh_02)

    mesh_01_triangle_bboxes = [compute_tri_boundingbox(t[1]) for t in mesh_01_triangles]
    mesh_02_triangle_bboxes = [compute_tri_boundingbox(t[1]) for t in mesh_02_triangles]

    t2_boundingbox = compute_mesh_boundingbox(mesh_02_triangles)
    t1_intersections = set()

    for i, triangle_1 in enumerate(mesh_01_triangles):
        # skip triangles whose face is already known to intersect
        if triangle_1[0] in t1_intersections:
            continue

        # test if the triangle's bounding box even intersects the other mesh bounding box
        if not mesh_01_triangle_bboxes[i].intersects(t2_boundingbox):
            continue

        for j, triangle_2 in enumerate(mesh_02_triangles):
            if not mesh_01_triangle_bboxes[i].intersects(mesh_02_triangle_bboxes[j]):
                continue

            if test_intersection([triangle_1[1], triangle_2[1]]):
                t1_intersections.add(triangle_1[0])
                break

    _select_faces(mesh_01, t1_intersections)
    print('num intersecting faces', len(t1_intersections))
    return sorted(t1_intersections)


def mollerIntersect(mesh_01=None, mesh_02=None):
    if mesh_01 is None:
        sel = om.MSelectionList()
        om.MGlobal.getActiveSelectionList(sel)
        if sel.length() < 2:
            raise RuntimeError('Select two meshes.')
        dag_01 = om.MDagPath()
        dag_02 = om.MDagPath()
        sel.getDagPath(0, dag_01)
        sel.getDagPath(1, dag_02)
    else:
        dag_01 = _get_dag_path(mesh_01)
        dag_02 = _get_dag_path(mesh_02)

    return select_intersecting_vertices(dag_01, dag_02)


# ---------- SELF INTERSECTION ------------ #

def mollerSelfIntersect(mesh_01=None):
    if mesh_01 is None:
        sel = om.MSelectionList()
        om.MGlobal.getActiveSelectionList(sel)
        if sel.length() < 1:
            raise RuntimeError('Select a mesh.')
        dag_01 = om.MDagPath()
        sel.getDagPath(0, dag_01)
    else:
        dag_01 = _get_dag_path(mesh_01)

    return select_self_intersecting_vertices(dag_01)


def _free_points(tri, shared_vertex):
    # the two points of a triangle that are not the shared vertex
    return [p for p, v in zip(tri[1], tri[2]) if v != shared_vertex]


def _shared_vertex_point(tri, shared_vertex):
    for p, v in zip(tri[1], tri[2]):
        if v == shared_vertex:
            return p


def select_self_intersecting_vertices(mesh_01):
    #
    # Will select the faces of a mesh that are deemed to be intersecting
    # with any other face on that selected mesh.
    #
    # Accepts:
    #  mesh_01 -  MDagPath object to run algorithm on
    #
    # Returns:
    # - list of intersecting face indices

    # [ faceIndex, triangle points, vertex indices, has intersection (0 or 1) ]
    mesh_01_triangles = get_mesh_triangles(mesh_01)
    mesh_01_triangle_bboxes = [compute_tri_boundingbox(t[1]) for t in mesh_01_triangles]
    numTriangles_mesh_01 = len(mesh_01_triangles)

    for i in range(numTriangles_mesh_01):
        tri_1 = mesh_01_triangles[i]
        tri1_vtx = set(tri_1[2])

        for j in range(i + 1, numTriangles_mesh_01):
            tri_2 = mesh_01_triangles[j]

            # triangles of the same face can't intersect
            if tri_1[0] == tri_2[0]:
                continue

            if not mesh_01_triangle_bboxes[i].intersects(mesh_01_triangle_bboxes[j]):
                continue

            shared = tri1_vtx.intersection(tri_2[2])
            numShared = len(shared)

            # Triangles sharing an edge cannot be intersecting, by definition.
            # Moller's algorithm sometimes reports this as an intersection.
            if numShared >= 2:
                continue

            if numShared == 1:
                # Moller's test always reports triangles touching at a vertex as
                # intersecting, so instead test the edge opposite the shared
                # vertex of each triangle against the other triangle.
                shared_vertex = next(iter(shared))
                vert0 = _shared_vertex_point(tri_1, shared_vertex)
                tri1_free = _free_points(tri_1, shared_vertex)
                tri2_free = _free_points(tri_2, shared_vertex)

                result = rti.rayTriangleIntersection(tri2_free[0], tri2_free[1],
                                                     vert0, tri1_free[0], tri1_free[1])
                if not result:
                    result = rti.rayTriangleIntersection(tri1_free[0], tri1_free[1],
                                                         vert0, tri2_free[0], tri2_free[1])
            else:
                result = test_intersection([tri_1[1], tri_2[1]])

            if result:
                tri_1[3] = 1
                tri_2[3] = 1

    faces = [t[0] for t in mesh_01_triangles if t[3]]
    _select_faces(mesh_01, faces)
    print('num intersecting faces', len(set(faces)))
    return sorted(set(faces))
