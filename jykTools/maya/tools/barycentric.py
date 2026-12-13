import numpy as np


import maya.cmds as cmds
import maya.api.OpenMaya as OpenMaya2

from jykTools.maya import common
from jykTools.maya.api import apiUtils
from jykTools.maya.tools import geometry
from jykTools.maya.plugins import pluginUtils

# getVertexCoordinates() relies on the compiled closestPoints plugin (not included in this repo).
pluginUtils.load("closestPoints")



def planeLineIntersection(xPlanePoint, xPlaneNormal, xLineA, xLineB, bSkipIfNotInsidePoints=False):
    '''
    Intersects the line through xLineA and xLineB with a plane.
    :param xPlanePoint: any point on the plane
    :param xPlaneNormal: the plane's normal (does not need to be normalized)
    :param bSkipIfNotInsidePoints: if True, return None when the hit lies outside the segment A-B
    :return: numpy array (x, y, z), or None if the line is parallel to the plane
    '''

    aPlanePoint = np.array(xPlanePoint, dtype=float)[0:3]
    aPlaneNormal = np.array(xPlaneNormal, dtype=float)[0:3]
    aLineA = np.array(xLineA, dtype=float)[0:3]
    aLineB = np.array(xLineB, dtype=float)[0:3]

    aRayStart = aLineA
    aRayDirection = (aLineB - aLineA)
    fLineLength = np.linalg.norm(aRayDirection)
    aRayNormal = aRayDirection / fLineLength

    # t = ((P0 - L0) . n) / (d . n)
    denom = np.dot(aRayNormal, aPlaneNormal)
    if abs(denom) < 1e-12:
        return None

    t = np.dot(aPlanePoint - aRayStart, aPlaneNormal) / denom
    if bSkipIfNotInsidePoints and (t < 0 or t > fLineLength):
        return None
    else:
        return aRayStart + aRayNormal * t



def isPointAbovePlane(xPoint, xPlanePoint, xPlaneNormal):
    aPoint = np.array(xPoint[0:3])
    aPlanePoint = np.array(xPlanePoint)[0:3]
    aPlaneNormal = np.array(xPlaneNormal)[3:3]
    fDot = np.sum(aPlaneNormal * (aPoint - aPlanePoint))
    return True if fDot > 0 else False



def transposeUV(aArray, uLength, vLength, itemSize):
    aArray = aArray.reshape(uLength, vLength, itemSize)
    aArray = aArray.swapaxes(0, 1)
    return aArray.ravel()




def getVertexCoordinates(sSourcesMeshes, sTargetMesh, iTargetIds=None, bMirror=False, bClosestVertex=False,
                         fProgressBarFunc=None, xSkipIndices=None, bUvs=False):
    '''
    Gets the barycentric coordinates for each target vertex in respect of the sources meshes points
    :param sSourcesMeshes:
    :param sTargetMesh:
    :param iTargetIds:
    :param bMirror:
    :param bClosestVertex:
    :param fProgressBarFunc:
    :param xSkipIndices:
    :param bUvs:
    :return: List of 2 dimensional numpy array of faceids, and 2 dimensional array of coords
    '''

    if cmds.objectType(sTargetMesh) == 'transform':
        sTargetShape = cmds.listRelatives(sTargetMesh, s=1, ni=1)[0]
    else:
        sTargetShape = sTargetMesh

    ##Getting all points of the target mesh
    sSourcesMeshes = common.toList(sSourcesMeshes)
    b2Dim = False
    if cmds.objectType(sTargetShape) == 'mesh':
        iVertCount = cmds.polyEvaluate(sTargetShape, vertex=True)
        aTargetPositionsTotal = np.array(cmds.xform('%s.vtx[*]' % sTargetShape, q=1, ws=1, t=1), dtype='float64').reshape(-1, 3)
    elif cmds.objectType(sTargetShape) == 'nurbsCurve':
        iVertCount = len(cmds.ls('%s.cv[*]'%sTargetShape, flatten=True))
        aTargetPositionsTotal = np.array(cmds.xform('%s.cv[*]' % sTargetShape, q=1, ws=1, t=1), dtype='float64').reshape(-1, 3)
    elif cmds.objectType(sTargetShape) == 'nurbsSurface':
        b2Dim =True
        uLength = len(cmds.ls('%s.cv[*][0]' % sTargetShape, flatten=True))
        vLength = len(cmds.ls('%s.cv[0][*]' % sTargetShape, flatten=True))
        iVertCount = uLength*vLength
        lst = []
        for i in range(vLength):
            lst += cmds.ls('%s.cv[*][%d]'%(sTargetShape,i), flatten=True)
        aTargetPositionsTotal = np.array(cmds.xform(lst, q=1, ws=1, t=1), dtype='float64').reshape(-1, 3)

    if bMirror:
        aTargetPositionsTotal[:, 0] *= -1

    #if iTargetIds == None:
    if isinstance(iTargetIds, np.ndarray):
            if iTargetIds.size == 0:
                aTargetIds = np.arange(cmds.polyEvaluate(sTargetMesh, vertex=True), dtype=int)
            else:
                aTargetIds = iTargetIds
    else:
        if iTargetIds == None:
            aTargetIds = np.arange(cmds.polyEvaluate(sTargetMesh, vertex=True), dtype=int)
        else:
            aTargetIds = np.array(iTargetIds, dtype=int)

    ##Now we'll get tfor each source mesh the closes points to the target meshes
    ##Get the closest points out of those arrays
    xSourcePositionsTotal = []
    xVertIds, xClosests, xFaceIds, xSourcePositions, xFaceCounts = [], [], [], [], []

    for s, sSourceMesh in enumerate(sSourcesMeshes):
        mSourceDagPath = apiUtils.getMDagPath(sSourceMesh, api2=True)
        mSourceMeshFn = OpenMaya2.MFnMesh(mSourceDagPath)
        xFaceCounts.append(mSourceMeshFn.numPolygons)
        tmpPos = cmds.xform('%s.vtx[*]' % sSourceMesh, q=1, ws=1, t=1)
        aSourcePositionsTotal = np.array(tmpPos, dtype='float64').reshape(-1, 3)
        xSourcePositionsTotal.append(aSourcePositionsTotal)

        if isinstance(xSkipIndices, list) and xSkipIndices[s] != None:
            sSkipComponents = ' '.join(geometry.createComponentsPath2(None, None, xSkipIndices[s], bMayaStandard=False))
        else:
            sSkipComponents = ''
            if sSourceMesh == sTargetMesh and not bMirror and len(iTargetIds) < iVertCount:
                if bClosestVertex:
                    sSkipComponents = ' '.join(geometry.createComponentsPath2)
                else:
                    aAllFacesToSkip = geometry.getAllVertexFaces(sTargetMesh, bNumpy=True, iIds=iTargetIds)
                    aAllFacesToSkip = np.unique(aAllFacesToSkip.flatten())
                    if aAllFacesToSkip[0] == -1:
                        aAllFacesToSkip = aAllFacesToSkip[1:]
                    sSkipComponents = ' '.join(geometry.createComponentsPath2(None, None, aAllFacesToSkip, bMayaStandard=False))
            else:
                sSkipComponents = ''

        fClosestArray = cmds.closestPoints(source=sTargetShape, target=sSourceMesh, skip=sSkipComponents,
                                           vertex=bClosestVertex, mirror=bMirror, doUvs=bUvs, arv=True)

        xSourcePositions.append(aSourcePositionsTotal)

        if fProgressBarFunc != None:
            fProgressBarFunc()

        if bClosestVertex:
            aClosestVertIds = np.array(fClosestArray, dtype='int')
            ##IF we are using nurbs, some tools aree different way of storing the ids (either by u by v or v by u)
            if b2Dim: aClosestVertIds = transposeUV(aClosestVertIds, uLength, vLength, 1)
            xClosests.append(aSourcePositionsTotal[aClosestVertIds[aTargetIds]])
            xVertIds.append(aClosestVertIds[aTargetIds])
        else:
            aClosestArray = np.array(fClosestArray, dtype='float64')
            if b2Dim: aClosestArray = transposeUV(aClosestArray, uLength, vLength, 4)
            aClosestArray = aClosestArray.reshape(-1, 4)
            xClosests.append(aClosestArray[aTargetIds, 0:3]) ##Getting just the positoins from the plugin/command result
            xFaceIds.append(np.array(aClosestArray[aTargetIds, 3], dtype=int)) ##Gettingjust the face ids from the plugin/command result

    ##Fined the closest mesh fo each vertex
    aDistances = np.zeros(aTargetIds.size * len(sSourcesMeshes)).reshape(len(sSourcesMeshes), -1)
    for s, aSourceMesh in enumerate(sSourcesMeshes):
        xDiffs = aTargetPositionsTotal[aTargetIds] - xClosests[s]
        aDistances[s] = np.sum(np.square(xDiffs), axis=-1)
    aClosestMeshes = np.argmin(aDistances, axis=0)

    if bClosestVertex: ##Closest vertex is much easier, its just getting ove vertex fr each vertex
        aClosestIndexAll = np.array(xVertIds, dtype=int).reshape(len(sSourcesMeshes), -1)
        aIndsSelected = aClosestIndexAll[aClosestMeshes, np.arange(aTargetIds.size)]
        return aIndsSelected, None, aClosestMeshes

    aFaceVerticesAll = np.zeros(aTargetIds.size * 4, dtype=int).reshape(-1, 4)
    aCoordsAll = np.zeros(aTargetIds.size * 4, dtype='float64').reshape(-1, 4)

    for s, sSourceMesh in enumerate(sSourcesMeshes):
        mSourceDagPath = apiUtils.getMDagPath(sSourceMesh, api2=True)
        mSourceIterPoly = OpenMaya2.MItMeshPolygon(mSourceDagPath)

        aInds = np.array(np.where(aClosestMeshes == s)[0], dtype=int)
        aClosests = xClosests[s][aInds]
        aTargetIdsMasked = aTargetIds[aInds]
        ##Find out what faces we have and their vertices

        aFaceIds = xFaceIds[s][aInds]

        aUsedFaces = np.unique(aFaceIds)
        iUsedFaces = aUsedFaces.size
        aFaceVertices = np.empty(iUsedFaces*4, dtype=int).reshape(-1, 4)
        aFaceVertices.fill(-1)
        aFaceIdMapper = np.zeros(xFaceCounts[s], dtype=int)
        aFaceIdMapper[aUsedFaces] = np.arange(iUsedFaces, dtype=int)
        for i in range(iUsedFaces):
            mSourceIterPoly.setIndex(aUsedFaces[i])
            mFaceVertices = mSourceIterPoly.getVertices()
            for k in range(min(len(mFaceVertices), 4)):
                aFaceVertices[i, k] = mFaceVertices[k]

        ##Make Array that holds all source vertices for each target vertex
        aPositions = xSourcePositions[s][aFaceVertices]
        idsMapped = aFaceIdMapper[aFaceIds]
        aSourcePositionsMapped = aPositions[idsMapped]
        aFaceVertexCounts = np.where(aFaceVertices[idsMapped, 3] == -1, 3, 4)
        aFaceVerticesAll[aInds] = aFaceVertices[idsMapped]

        ##Call the magic finction and fill all the arrays
        aCoordsAll[aInds] = getBarycentricCoords(aClosests, aSourcePositionsMapped, aFaceVertexCounts)

    return aFaceVerticesAll, aCoordsAll, aClosestMeshes
    #Complete


def getSignedBarycentric3D(aPs, aSourcePositions):
    aAs = aSourcePositions[:, 0]
    aBs = aSourcePositions[:, 1]
    aCs = aSourcePositions[:, 2]
    v0s = aBs - aAs
    v1s = aCs - aAs
    v2s = aPs - aAs
    d00 = np.sum(v0s * v0s, axis=1)
    d01 = np.sum(v0s * v1s, axis=1)
    d11 = np.sum(v1s * v1s, axis=1)
    d20 = np.sum(v2s * v0s, axis=1)
    d21 = np.sum(v2s * v1s, axis=1)
    denoms = d00 * d11 - d01 * d01

    vs = (d11 * d20 - d01 * d21) / denoms
    ws = (d00 * d21 - d01 * d20) / denoms
    us = 1 - vs - ws
    return np.array(zip(us, vs, ws))


def getBarycentricCoords(aClosests, aSourcePositions, aFaceVertexCounts, iSizeLimit=4):
    '''
    Finds coords fpr quads, triangles lines and points
    param aClosests: numpy array of shape
    :param aSourcePositions:numpy array of shape
    :param aFaceVertexCounts: numpy array of shape
    :return: numpy array of shape
    '''

    aCoords = np.zeros(aClosests.shape[0] * iSizeLimit, dtype='float64').reshape(-1, iSizeLimit)

    ##Quads we'll get the approx 4 quads around the point. The way the fnction calculates everything
    ## is for all faces at once: vertexA of all faces, vertexB of all caes,

    aQuadVerts = np.where(aFaceVertexCounts == 4)[0]
    if aQuadVerts.size:
        aSourcePositionsQuad = aSourcePositions[aQuadVerts]

        aEdgeLengths = np.zeros(aSourcePositionsQuad.shape[0]*4, dtype='float64').reshape(-1, 4)
        aEdgeDiffs = np.zeros_like(aSourcePositionsQuad)
        aEdgeNorms = np.zeros_like(aSourcePositionsQuad)
        for i in range(4): ## 4 means all for edges (of all faces at once)
            aEdgeDiffs[:, i] = aSourcePositionsQuad[:, (i+1)%4] - aSourcePositionsQuad[:, i]
            aEdgeLengths[:, i] = np.sqrt(np.sum(np.square(aEdgeDiffs[:, i]), axis=-1))
            aEdgeNorms[:, i] = aEdgeDiffs[:, i] / aEdgeLengths[:, i].reshape(-1, 1)

        ##Get the moiddle points that we need for barycentric coordinates on quads, using closest points

        aLengthsToLines = np.zeros(aClosests[aQuadVerts].shape[0] * 4).reshape(-1, 4)
        for i in range(4):
            aDiff = aClosests[aQuadVerts] - aSourcePositionsQuad[:, i]
            aDot = np.sum((aEdgeNorms[:, i] * aDiff), axis=-1)
            ts = aDot / aEdgeLengths[:, i]
            ts = ts.reshape(-1, 1)
            aVec = aSourcePositionsQuad[:, i] * (1-ts) + aSourcePositionsQuad[:, (i+1) % 4] * (ts)
            aLengthsToLines[:, i] = np.sqrt(np.sum(np.square(aClosests[aQuadVerts] - aVec), axis=1))

        aHeightPercs = (aLengthsToLines[:, 0] / (aLengthsToLines[:, 2] + aLengthsToLines[:, 0])).reshape(-1, 1)
        aHeightPercs = np.nan_to_num(aHeightPercs)

        aWidthPerc = (aLengthsToLines[:, 3] / (aLengthsToLines[:, 3] + aLengthsToLines[:, 1])).reshape(-1, 1)
        aWidthPerc = np.nan_to_num(aWidthPerc)

        ## aMids are the percentages of where the 4 sub rectangles hits the edge of the faces
        aMids = np.zeros(aClosests[aQuadVerts].shape[0] * 4 * 3, dtype='float64').reshape(-1, 4, 3)
        aMids[:, 0] = aSourcePositionsQuad[:, 1] * aWidthPerc + aSourcePositionsQuad[:, 0] * (1-aWidthPerc)
        aMids[:, 2] = aSourcePositionsQuad[:, 2] * aWidthPerc + aSourcePositionsQuad[:, 3] * (1-aWidthPerc)
        aMids[:, 1] = aSourcePositionsQuad[:, 2] * aHeightPercs + aSourcePositionsQuad[:, 1] * (1-aHeightPercs)
        aMids[:, 3] = aSourcePositionsQuad[:, 3] * aHeightPercs + aSourcePositionsQuad[:, 0] * (1-aHeightPercs)

        ##Now calcualte the areas using those middle points, AIs operates on all faces at once (vertexA of all faces, vertexB of all faces, ....)

        def _getQuadAreas(As, Bs, Cs, Ds):
            a = np.sqrt(np.sum(np.square(Bs-As), axis=1))
            b = np.sqrt(np.sum(np.square(Cs-Bs), axis=1))
            c = np.sqrt(np.sum(np.square(As-Cs), axis=1))
            s = (a + b + c) * 0.5
            aAreas = np.sqrt(s*(s-a)*(s-b)*(s-c))
            a = np.sqrt(np.sum(np.square(Ds-As), axis =1))
            b = np.sqrt(np.sum(np.square(Cs-Ds), axis =1))
            s = (a + b + c) * 0.5
            aAreas += np.sqrt(s*(s-a)*(s-b)*(s-c))
            return aAreas

        aAreas = np.ones(aClosests[aQuadVerts].shape[0] * 4, dtype='float64').reshape(-1, 4)
        aAreas[:, 0] = _getQuadAreas(aSourcePositionsQuad[:, 2], aMids[:, 1], aClosests[aQuadVerts], aMids[:, 2])
        aAreas[:, 1] = _getQuadAreas(aSourcePositionsQuad[:, 3], aMids[:, 3], aClosests[aQuadVerts], aMids[:, 2])
        aAreas[:, 2] = _getQuadAreas(aSourcePositionsQuad[:, 0], aMids[:, 0], aClosests[aQuadVerts], aMids[:, 3])
        aAreas[:, 3] = _getQuadAreas(aSourcePositionsQuad[:, 1], aMids[:, 0], aClosests[aQuadVerts], aMids[:, 1])

        aAreas = np.nan_to_num(aAreas)
        ##And finally the coordinates using the areas
        aTotalAreas = np.sum(aAreas, axis=-1)
        aCoords[aQuadVerts] = aAreas / aTotalAreas.reshape(-1, 1)
        aZeroAreas = np.where(aTotalAreas == 0)[0]
        aCoords[aZeroAreas] = np.array([0.25, 0.25, 0.25, 0.25])

    ##Triangles For triangles we just uise the normal barycentric algorithm you find in math books

    aTriangledVerts = np.where(aFaceVertexCounts == 3)[0]
    if aTriangledVerts.size:
        def _getTriangleAreas(As, Bs, Cs):
            a = np.sqrt(np.sum(np.square(Bs-As), axis=1))
            b = np.sqrt(np.sum(np.square(Cs-Bs), axis=1))
            c = np.sqrt(np.sum(np.square(As-Cs), axis=1))
            s = (a + b + c) * 0.5
            aAreaSquared = s*(s-a)*(s-b)*(s-c)
            aAreaSquared = np.where(aAreaSquared < 0.0000000001, 0.00000000001, aAreaSquared)
            aAreas = np.sqrt(aAreaSquared)
            return aAreas

        aAreas = np.ones(aTriangledVerts.size * 3, dtype='float64').reshape(-1, 3)
        aAreas[:, 0] = _getTriangleAreas(aClosests[aTriangledVerts], aSourcePositions[aTriangledVerts, 1], aSourcePositions[aTriangledVerts, 2])
        aAreas[:, 1] = _getTriangleAreas(aClosests[aTriangledVerts], aSourcePositions[aTriangledVerts, 0], aSourcePositions[aTriangledVerts, 2])
        aAreas[:, 2] = _getTriangleAreas(aClosests[aTriangledVerts], aSourcePositions[aTriangledVerts, 0], aSourcePositions[aTriangledVerts, 1])
        aTotalAreas = _getTriangleAreas(aSourcePositions[aTriangledVerts, 0], aSourcePositions[aTriangledVerts, 1], aSourcePositions[aTriangledVerts, 2]) #
        aCoords[aTriangledVerts, 0:3] = aAreas / aTotalAreas.reshape(-1, 1)

    ##Lines
    aLineVerts = np.where(aFaceVertexCounts == 2)[0]
    if aLineVerts.size:
        aVerts = aSourcePositions[aLineVerts, 0:2]
        aRepeated  = np.repeat(aClosests[aLineVerts].reshape(-1,1,3), 2, axis=1)
        aDiff = aVerts - aRepeated
        aLengths = np.sqrt(np.sum(np.squre(aDiff), axis=-1))
        aLengths /= np.sum(aLengths, axis=-1).reshape(-1, 1)
        aCoords[aLineVerts, 0:2] = 1-aLengths

    ##Points
    aPointVerts = np.where(aFaceVertexCounts == 1)[0]
    if aPointVerts.size:
        aCoords[aPointVerts, 0] = 1

    return aCoords
    ##Complete




def transposeUV(aArray, uLength, vLength, itemSize):
    aArray = aArray.reshape(uLength, vLength, itemSize)
    aArray = aArray.swapaxes(0, 1)
    return aArray.ravel()

    #complete


















