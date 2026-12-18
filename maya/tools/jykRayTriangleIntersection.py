#__author__ = 'jyeokhoo'

'''
Line segment and triangle intersection, used for self intersections.

Utilising the Moller-Trumbore ray-triangle intersection algorithm
(Tomas Moller and Ben Trumbore, "Fast, Minimum Storage Ray/Triangle Intersection", 1997).
Based on Andy van Straten's RayTriangleIntersection.py (2014).

No Maya dependencies, can be used outside Maya.
'''

import numpy as np


fEpsilon = 10e-8



def cross(aA, aB):
    '''
    Cross product of two 3d vectors. Quicker than np.cross for single vectors.
    '''
    return np.array([aA[1]*aB[2] - aA[2]*aB[1],
                     aA[2]*aB[0] - aA[0]*aB[2],
                     aA[0]*aB[1] - aA[1]*aB[0]])



def rayTriangleIntersection(xStart, xEnd, xVert0, xVert1, xVert2):
    '''
    Checks if the line segment xStart - xEnd goes through the triangle.
    :param xStart: start of the line
    :param xEnd: end of the line
    :param xVert0, xVert1, xVert2: triangle points
    :return: True if they intersect
    '''
    aStart = np.array(xStart)[0:3]
    aVert0 = np.array(xVert0)[0:3]

    aDirection = np.array(xEnd)[0:3] - aStart
    fLineLength = np.linalg.norm(aDirection)
    if fLineLength == 0.0:
        return False
    aDirection = aDirection / fLineLength

    aEdge1 = np.array(xVert1)[0:3] - aVert0
    aEdge2 = np.array(xVert2)[0:3] - aVert0

    ##Determinant, near 0 means the line is parallel to the triangle.
    ##Tolerance is scaled to the triangle size so it works for small and big meshes.
    aP = cross(aDirection, aEdge2)
    fDet = np.dot(aEdge1, aP)
    fTolerance = fEpsilon * np.linalg.norm(aEdge1) * np.linalg.norm(aEdge2)
    if -fTolerance < fDet < fTolerance:
        return False

    fInvDet = 1.0 / fDet
    aT = aStart - aVert0

    ##Barycentric u
    u = np.dot(aT, aP) * fInvDet
    if u < 0.0 or u > 1.0:
        return False

    ##Barycentric v
    aQ = cross(aT, aEdge1)
    v = np.dot(aDirection, aQ) * fInvDet
    if v < 0.0 or u + v > 1.0:
        return False

    ##Distance along the line, has to be within the segment
    t = np.dot(aEdge2, aQ) * fInvDet
    if t < 0.0 or t > fLineLength:
        return False

    return True
