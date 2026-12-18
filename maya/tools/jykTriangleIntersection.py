#__author__ = 'jyeokhoo'

'''
Finds intersecting faces between two meshes, or within one mesh.

Utilising Tomas Moller's triangle-triangle intersection test
(Tomas Moller, "A Fast Triangle-Triangle Intersection Test", 1997),
and the Moller-Trumbore ray-triangle test for triangles sharing a vertex.
Based on Andy van Straten's TriangleTriangleIntersection.py (2014).

Needs numpy, Python 3 (Maya 2022+).
Points are in world space, no need to freeze transforms.

Usage:
    from jykTools.maya.tools import jykTriangleIntersection as triIntersect

    ##Selects faces on the first mesh that intersect the second
    triIntersect.mollerIntersect()                      #from selection
    triIntersect.mollerIntersect('pSphere1', 'pCube1')

    ##Selects self intersecting faces
    triIntersect.mollerSelfIntersect()                  #from selection
    triIntersect.mollerSelfIntersect('pSphere1')

    ##bUseKdTree=True uses a kd-tree to find nearby triangles, quicker on dense meshes
    triIntersect.mollerIntersect('pSphere1', 'pCube1', bUseKdTree=True)
    triIntersect.mollerSelfIntersect('pSphere1', bUseKdTree=True)
'''

import numpy as np

import maya.cmds as cmds
import maya.OpenMaya as OpenMaya

from jykTools.maya.tools import jykRayTriangleIntersection as rayTri


fEpsilon = 10e-8



##########################################################################################################################
##
##
##
### DEBUG

def rayTriangleFromLocators():
    '''
    Select 3 locators for the triangle, then 2 for the line.
    '''
    sLocs = cmds.ls(os=True)
    aPoints = [np.array(cmds.xform(sLoc, q=1, t=1, ws=1)) for sLoc in sLocs[:5]]
    return rayTri.rayTriangleIntersection(aPoints[3], aPoints[4], aPoints[0], aPoints[1], aPoints[2])



def trianglesFromLocators():
    '''
    Select 6 locators, 3 per triangle. Returns the two triangles for testIntersection.
    '''
    sLocs = cmds.ls(sl=True)
    aPoints = [np.array(cmds.xform(sLoc, q=1, t=1, ws=1)) for sLoc in sLocs[:6]]
    return [aPoints[0:3], aPoints[3:6]]



def drawLoc(xPos):
    sLoc = cmds.spaceLocator()[0]
    cmds.xform(sLoc, ws=1, t=(xPos[0], xPos[1], xPos[2]), a=1)
    return sLoc



def drawTriangle(aTri):
    for aPoint in aTri:
        drawLoc(aPoint)



##########################################################################################################################
##
##
##
### VECTORS

def distSquared(xA, xB):
    return float(np.sum((np.array(xA) - np.array(xB))**2))



def centerPoint(aTri):
    return (np.array(aTri[0]) + np.array(aTri[1]) + np.array(aTri[2])) / 3.0



def getTriNormal(aTri):
    return rayTri.cross(np.subtract(aTri[1], aTri[0]), np.subtract(aTri[2], aTri[0]))



##########################################################################################################################
##
##
##
### TRIANGLE TRIANGLE

def getPlaneDistances(aPlaneTri, aOtherTri):
    '''
    Signed distances from aOtherTri's points to the plane of aPlaneTri.
    :return: plane normal, list of 3 distances
    '''
    aNormal = getTriNormal(aPlaneTri)
    fD = -np.dot(aNormal, aPlaneTri[0])
    fDists = [np.dot(aNormal, aPoint) + fD for aPoint in aOtherTri]

    ##Snap tiny distances to 0, same as Moller
    return aNormal, [0.0 if abs(f) < fEpsilon else f for f in fDists]



def signedDistCheck(aTriangles):
    '''
    Quick rejection, checks if a triangle is fully on one side of the other's plane.
    :return: (0, None) no intersection, (2, None) coplanar intersection,
             (1, distances) could intersect, run intervalTest.
    '''
    aTriA, aTriB = aTriangles
    fAllDists = []

    for aPlaneTri, aOtherTri in ((aTriB, aTriA), (aTriA, aTriB)):
        aNormal, fDists = getPlaneDistances(aPlaneTri, aOtherTri)

        ##All on one side
        if fDists[0]*fDists[1] > 0 and fDists[0]*fDists[2] > 0:
            return 0, None

        ##Coplanar
        if fDists[0] == 0 and fDists[1] == 0 and fDists[2] == 0:
            if coplanarTriTri(aNormal, aOtherTri, aPlaneTri):
                return 2, None
            return 0, None

        fAllDists.append(fDists)

    return 1, fAllDists



def coplanarTriTri(aNormal, aTriA, aTriB):
    '''
    Intersection test for triangles on the same plane.
    '''
    ##Project onto the axis aligned plane where the triangles are the biggest
    fAbsN = [abs(f) for f in aNormal[0:3]]
    if fAbsN[0] > fAbsN[1]:
        iAxes = (1, 2) if fAbsN[0] > fAbsN[2] else (0, 1)
    else:
        iAxes = (0, 1) if fAbsN[2] > fAbsN[1] else (0, 2)

    ##Edges against edges
    for i in range(3):
        if edgeAgainstTriEdges(aTriA[i], aTriA[(i+1) % 3], aTriB, iAxes):
            return True

    ##One triangle fully inside the other
    if isPointInTri(aTriA[0], aTriB, iAxes) or isPointInTri(aTriB[0], aTriA, iAxes):
        return True

    return False



def edgeEdgeTest(aV0, aP0, aP1, fAx, fAy, iAxes):
    '''
    Franklin Antonio's edge-edge test, as used by Moller.
    '''
    i0, i1 = iAxes
    fBx = aP0[i0] - aP1[i0]
    fBy = aP0[i1] - aP1[i1]
    fCx = aV0[i0] - aP0[i0]
    fCy = aV0[i1] - aP0[i1]

    f = fAy*fBx - fAx*fBy
    d = fBy*fCx - fBx*fCy

    if (f > 0 and 0 <= d <= f) or (f < 0 and f <= d <= 0):
        e = fAx*fCy - fAy*fCx
        if f > 0:
            return 0 <= e <= f
        return f <= e <= 0

    return False



def edgeAgainstTriEdges(aP0, aP1, aTri, iAxes):
    i0, i1 = iAxes
    fAx = aP1[i0] - aP0[i0]
    fAy = aP1[i1] - aP0[i1]

    for i in range(3):
        if edgeEdgeTest(aP0, aTri[i], aTri[(i+1) % 3], fAx, fAy, iAxes):
            return True

    return False



def isPointInTri(aPoint, aTri, iAxes):
    '''
    Is aPoint inside aTri, both projected onto iAxes.
    '''
    i0, i1 = iAxes
    fSides = []
    for i in range(3):
        aA = aTri[i]
        aB = aTri[(i+1) % 3]
        a = aB[i1] - aA[i1]
        b = -(aB[i0] - aA[i0])
        c = -a*aA[i0] - b*aA[i1]
        fSides.append(a*aPoint[i0] + b*aPoint[i1] + c)

    return fSides[0]*fSides[1] > 0.0 and fSides[0]*fSides[2] > 0.0



def getInterval(fProjs, fDists):
    '''
    Where the triangle crosses the intersection line of the two planes.
    Same as Moller's COMPUTE_INTERVALS, handles points lying on the other plane.
    :return: (t1, t2) unsorted, or None if coplanar
    '''
    if fDists[0]*fDists[1] > 0:
        iLone, iA, iB = 2, 0, 1
    elif fDists[0]*fDists[2] > 0:
        iLone, iA, iB = 1, 0, 2
    elif fDists[1]*fDists[2] > 0 or fDists[0] != 0:
        iLone, iA, iB = 0, 1, 2
    elif fDists[1] != 0:
        iLone, iA, iB = 1, 0, 2
    elif fDists[2] != 0:
        iLone, iA, iB = 2, 0, 1
    else:
        return None

    fIntervals = []
    for iOther in (iA, iB):
        fIntervals.append(fProjs[iLone] + (fProjs[iOther] - fProjs[iLone]) * fDists[iLone] / (fDists[iLone] - fDists[iOther]))

    return fIntervals[0], fIntervals[1]



def intervalTest(aTriangles, fDistances):
    '''
    Checks if the triangles overlap along the intersection line of their planes.
    '''
    aTriA, aTriB = aTriangles
    aNormalA = getTriNormal(aTriA)
    aNormalB = getTriNormal(aTriB)

    ##Direction of the intersection line
    aDirection = rayTri.cross(aNormalA, aNormalB)
    fLength = np.linalg.norm(aDirection)
    if fLength < fEpsilon:
        return False
    aDirection = aDirection / fLength

    xIntervalA = getInterval([np.dot(aDirection, aPoint) for aPoint in aTriA], fDistances[0])
    xIntervalB = getInterval([np.dot(aDirection, aPoint) for aPoint in aTriB], fDistances[1])

    ##Should already be caught by signedDistCheck
    if xIntervalA is None or xIntervalB is None:
        return coplanarTriTri(aNormalA, aTriA, aTriB)

    fMinA, fMaxA = sorted(xIntervalA)
    fMinB, fMaxB = sorted(xIntervalB)

    return not (fMaxA < fMinB or fMaxB < fMinA)



def testIntersection(aTriangles):
    '''
    Moller triangle-triangle test.
    :param aTriangles: [triangleA, triangleB], each a list of 3 points
    :return: True if they intersect
    '''
    iResult, fDistances = signedDistCheck(aTriangles)
    if iResult == 2:
        return True
    if iResult == 0:
        return False

    return intervalTest(aTriangles, fDistances)



##########################################################################################################################
##
##
##
### BOUNDING BOXES

def getTriBoundingBox(aTri):
    fMin = [min(aPoint[i] for aPoint in aTri) for i in range(3)]
    fMax = [max(aPoint[i] for aPoint in aTri) for i in range(3)]
    return OpenMaya.MBoundingBox(OpenMaya.MPoint(*fMin), OpenMaya.MPoint(*fMax))



def getMeshBoundingBox(xTriangles):
    mBBox = OpenMaya.MBoundingBox()
    for xTri in xTriangles:
        for aPoint in xTri[1]:
            mBBox.expand(OpenMaya.MPoint(aPoint[0], aPoint[1], aPoint[2]))
    return mBBox



##########################################################################################################################
##
##
##
### KD TREE

class KdTree(object):
    '''
    Simple kd-tree of 3d points, for finding all points within a radius.
    '''
    def __init__(self, xPoints, iLeafSize=16):
        self.aPoints = np.asarray(xPoints, dtype=float).reshape(-1, 3)
        self.iLeafSize = iLeafSize
        self.xRoot = self._build(np.arange(len(self.aPoints))) if len(self.aPoints) else None


    def _build(self, aIds):
        ##Leaf, array of point ids
        if len(aIds) <= self.iLeafSize:
            return aIds

        ##Split on the axis with the biggest spread
        aPoints = self.aPoints[aIds]
        iAxis = int(np.argmax(aPoints.max(axis=0) - aPoints.min(axis=0)))
        aSorted = aIds[np.argsort(aPoints[:, iAxis])]
        iMid = len(aSorted) // 2
        fSplit = self.aPoints[aSorted[iMid], iAxis]

        ##Node, (axis, split value, left <= split, right >= split)
        return (iAxis, fSplit, self._build(aSorted[:iMid]), self._build(aSorted[iMid:]))


    def queryRadius(self, xPoint, fRadius):
        '''
        :return: list of point ids within fRadius of xPoint
        '''
        aPoint = np.asarray(xPoint, dtype=float)[0:3]
        iFound = []
        xStack = [self.xRoot] if self.xRoot is not None else []

        while xStack:
            xNode = xStack.pop()
            if isinstance(xNode, np.ndarray):
                fDists = np.sum((self.aPoints[xNode] - aPoint)**2, axis=1)
                iFound.extend(xNode[fDists <= fRadius*fRadius].tolist())
            else:
                iAxis, fSplit, xLeft, xRight = xNode
                if aPoint[iAxis] - fRadius <= fSplit:
                    xStack.append(xLeft)
                if aPoint[iAxis] + fRadius >= fSplit:
                    xStack.append(xRight)

        return iFound



def getTriSpheres(xTriangles):
    '''
    Bounding sphere of each triangle, centered on its center point.
    :return: numpy array of centers, numpy array of radii, biggest radius
    '''
    aCenters = np.array([centerPoint(xTri[1]) for xTri in xTriangles]).reshape(-1, 3)
    fRadii = np.array([max(np.linalg.norm(aPoint - aCenter) for aPoint in xTri[1])
                       for xTri, aCenter in zip(xTriangles, aCenters)])
    fMaxRadius = float(fRadii.max()) if len(fRadii) else 0.0
    return aCenters, fRadii, fMaxRadius



##########################################################################################################################
##
##
##
### MESH

def getDagPath(sMesh):
    mSel = OpenMaya.MSelectionList()
    mSel.add(sMesh)
    mDagPath = OpenMaya.MDagPath()
    mSel.getDagPath(0, mDagPath)
    return mDagPath



def getSelectedDagPaths(iCount):
    mSel = OpenMaya.MSelectionList()
    OpenMaya.MGlobal.getActiveSelectionList(mSel)
    if mSel.length() < iCount:
        raise RuntimeError('Select %d mesh%s.' % (iCount, 'es' if iCount > 1 else ''))

    mDagPaths = []
    for i in range(iCount):
        mDagPath = OpenMaya.MDagPath()
        mSel.getDagPath(i, mDagPath)
        mDagPaths.append(mDagPath)
    return mDagPaths



def getMeshTriangles(mDagPath):
    '''
    Gets every triangle of the mesh in world space.
    :return: list of [faceId, [3 points as numpy arrays], [3 vertex ids], bIntersecting]
    '''
    mIter = OpenMaya.MItMeshPolygon(mDagPath)
    mUtil = OpenMaya.MScriptUtil()
    iPtr = mUtil.asIntPtr()
    xTriangles = []

    while not mIter.isDone():
        if mIter.hasValidTriangulation():
            mIter.numTriangles(iPtr)
            for i in range(mUtil.getInt(iPtr)):
                mPoints = OpenMaya.MPointArray()
                mVertIds = OpenMaya.MIntArray()
                mIter.getTriangle(i, mPoints, mVertIds, OpenMaya.MSpace.kWorld)

                aPoints = [np.array([mPoints[j].x, mPoints[j].y, mPoints[j].z]) for j in range(3)]
                xTriangles.append([mIter.index(), aPoints, [mVertIds[j] for j in range(3)], False])

        mIter.next()

    return xTriangles



def selectFaces(mDagPath, iFaces):
    mFaceIds = OpenMaya.MIntArray()
    for iFace in sorted(set(iFaces)):
        mFaceIds.append(iFace)

    mFnComp = OpenMaya.MFnSingleIndexedComponent()
    mComponents = mFnComp.create(OpenMaya.MFn.kMeshPolygonComponent)
    mFnComp.addElements(mFaceIds)

    mSel = OpenMaya.MSelectionList()
    mSel.add(mDagPath, mComponents)
    OpenMaya.MGlobal.setActiveSelectionList(mSel)



##########################################################################################################################
##
##
##
### MESH TO MESH

def selectIntersectingFaces(mDagPathA, mDagPathB, bUseKdTree=False):
    '''
    Selects the faces on mesh A that intersect any face on mesh B.
    :param bUseKdTree: only test triangles of mesh B that are close, found with a kd-tree
    :return: sorted list of face ids on mesh A
    '''
    xTrianglesA = getMeshTriangles(mDagPathA)
    xTrianglesB = getMeshTriangles(mDagPathB)

    mBBoxesA = [getTriBoundingBox(xTri[1]) for xTri in xTrianglesA]
    mBBoxesB = [getTriBoundingBox(xTri[1]) for xTri in xTrianglesB]
    mMeshBBoxB = getMeshBoundingBox(xTrianglesB)

    if bUseKdTree:
        ##Triangles can only touch if their centers are within both bounding sphere radii
        aCentersA, fRadiiA, fMaxRadiusA = getTriSpheres(xTrianglesA)
        aCentersB, fRadiiB, fMaxRadiusB = getTriSpheres(xTrianglesB)
        oTreeB = KdTree(aCentersB)

    iHitFaces = set()
    for i, xTriA in enumerate(xTrianglesA):
        ##Face already found or triangle not near mesh B
        if xTriA[0] in iHitFaces or not mBBoxesA[i].intersects(mMeshBBoxB):
            continue

        if bUseKdTree:
            iCandidates = sorted(oTreeB.queryRadius(aCentersA[i], fRadiiA[i] + fMaxRadiusB))
        else:
            iCandidates = range(len(xTrianglesB))

        for j in iCandidates:
            if mBBoxesA[i].intersects(mBBoxesB[j]) and testIntersection([xTriA[1], xTrianglesB[j][1]]):
                iHitFaces.add(xTriA[0])
                break

    selectFaces(mDagPathA, iHitFaces)
    print('%d intersecting faces' % len(iHitFaces))
    return sorted(iHitFaces)



def mollerIntersect(sMeshA=None, sMeshB=None, bUseKdTree=False):
    '''
    Selects the faces on sMeshA that intersect sMeshB. Uses the selection if no meshes are given.
    :param bUseKdTree: use a kd-tree to find nearby triangles, quicker on dense meshes
    '''
    if sMeshA is None:
        mDagPathA, mDagPathB = getSelectedDagPaths(2)
    else:
        mDagPathA, mDagPathB = getDagPath(sMeshA), getDagPath(sMeshB)

    return selectIntersectingFaces(mDagPathA, mDagPathB, bUseKdTree=bUseKdTree)



##########################################################################################################################
##
##
##
### SELF INTERSECTION

def splitSharedTri(xTri, iSharedVert):
    '''
    :return: point of the shared vertex, the two other points
    '''
    aShared = None
    aOthers = []
    for aPoint, iVert in zip(xTri[1], xTri[2]):
        if iVert == iSharedVert:
            aShared = aPoint
        else:
            aOthers.append(aPoint)
    return aShared, aOthers



def selectSelfIntersectingFaces(mDagPath, bUseKdTree=False):
    '''
    Selects the faces of a mesh that intersect any other face on the same mesh.
    :param bUseKdTree: only test triangles that are close, found with a kd-tree
    :return: sorted list of face ids
    '''
    xTriangles = getMeshTriangles(mDagPath)
    mBBoxes = [getTriBoundingBox(xTri[1]) for xTri in xTriangles]
    iTriCount = len(xTriangles)

    if bUseKdTree:
        aCenters, fRadii, fMaxRadius = getTriSpheres(xTriangles)
        oTree = KdTree(aCenters)

    for i in range(iTriCount):
        xTriA = xTriangles[i]

        if bUseKdTree:
            ##Only triangles after this one, same as the regular loop
            iCandidates = sorted(j for j in oTree.queryRadius(aCenters[i], fRadii[i] + fMaxRadius) if j > i)
        else:
            iCandidates = range(i + 1, iTriCount)

        for j in iCandidates:
            xTriB = xTriangles[j]

            ##Same face, or too far apart
            if xTriA[0] == xTriB[0] or not mBBoxes[i].intersects(mBBoxes[j]):
                continue

            iShared = set(xTriA[2]).intersection(xTriB[2])

            ##Sharing an edge, can't intersect. Moller can report these as hits.
            if len(iShared) >= 2:
                continue

            if len(iShared) == 1:
                ##Moller always hits triangles touching at a vertex,
                ##so test the edge opposite the shared vertex against the other triangle, both ways.
                iSharedVert = next(iter(iShared))
                aShared, aOthersA = splitSharedTri(xTriA, iSharedVert)
                aShared, aOthersB = splitSharedTri(xTriB, iSharedVert)

                bHit = rayTri.rayTriangleIntersection(aOthersB[0], aOthersB[1], aShared, aOthersA[0], aOthersA[1]) or \
                       rayTri.rayTriangleIntersection(aOthersA[0], aOthersA[1], aShared, aOthersB[0], aOthersB[1])
            else:
                bHit = testIntersection([xTriA[1], xTriB[1]])

            if bHit:
                xTriA[3] = True
                xTriB[3] = True

    iHitFaces = sorted(set(xTri[0] for xTri in xTriangles if xTri[3]))
    selectFaces(mDagPath, iHitFaces)
    print('%d self intersecting faces' % len(iHitFaces))
    return iHitFaces



def mollerSelfIntersect(sMesh=None, bUseKdTree=False):
    '''
    Selects the self intersecting faces of sMesh. Uses the selection if no mesh is given.
    :param bUseKdTree: use a kd-tree to find nearby triangles, quicker on dense meshes
    '''
    mDagPath = getSelectedDagPaths(1)[0] if sMesh is None else getDagPath(sMesh)
    return selectSelfIntersectingFaces(mDagPath, bUseKdTree=bUseKdTree)
