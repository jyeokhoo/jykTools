# Tests for intersections between a line segment and a triangle
#
# Initially written as a helper method for detecting self intersections
# by Andy van Straten - 10 Oct 2014
# Modified by Jeremy Yeo-Khoo 2022
#
# Implements Moller Trumbore ray-triangle intersection, limited to the
# segment between two points.
#
# This module has no Maya dependencies, so it can be used and tested
# outside Maya.

import numpy

# Relative tolerance. It is scaled by the size of the triangle, so the
# parallel test behaves the same for tiny and huge geometry.
EPSILON = 10e-8


def pyCross(a, b):
    # .. because numpy.cross is slow for single 3-vectors
    x = (a[1] * b[2]) - (a[2] * b[1])
    y = (a[2] * b[0]) - (a[0] * b[2])
    z = (a[0] * b[1]) - (a[1] * b[0])
    return numpy.array([x, y, z])


def rayTriangleIntersection(orig, p2, vert0, vert1, vert2):
    # Does the line segment orig -> p2 intersect the triangle vert0, vert1, vert2?
    #
    # Returns:
    #   1 if it does, 0 if it doesn't

    # direction and length of the segment
    dir = numpy.subtract(p2, orig)
    seg_length = numpy.linalg.norm(dir)
    if seg_length == 0.0:
        return 0
    dir = dir / seg_length

    # find vectors for two edges sharing vert0
    edge1 = numpy.subtract(vert1, vert0)
    edge2 = numpy.subtract(vert2, vert0)

    # begin calculating determinant - also used to calculate U parameter
    pvec = pyCross(dir, edge2)
    det = numpy.dot(edge1, pvec)

    # no one-sided culling: we care about both sides of the triangle.
    # If the determinant is near zero, the segment is parallel to the plane.
    tolerance = EPSILON * numpy.linalg.norm(edge1) * numpy.linalg.norm(edge2)
    if -tolerance < det < tolerance:
        return 0

    inv_det = 1.0 / det

    # distance from vert0 to the segment origin
    tvec = numpy.subtract(orig, vert0)

    # calculate the u parameter and test bounds
    u = numpy.dot(tvec, pvec) * inv_det
    if u < 0.0 or u > 1.0:
        return 0

    # calculate the v parameter and test bounds
    qvec = pyCross(tvec, edge1)
    v = numpy.dot(dir, qvec) * inv_det
    if v < 0.0 or (u + v) > 1.0:
        return 0

    # t is the distance along the segment to the plane of the triangle.
    # If it is negative, the segment is heading away from the triangle.
    t = numpy.dot(edge2, qvec) * inv_det
    if t < 0.0:
        return 0

    # the hit must lie within the segment, not just on the infinite ray
    if t > seg_length:
        return 0

    return 1
