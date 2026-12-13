import numpy as np
import re

import maya.cmds as cmds
import maya.api.OpenMaya as OpenMaya2
import maya.OpenMaya as OpenMaya
import maya.mel as mel


from jykTools.maya.api import apiUtils
from jykTools.maya import common
from jykTools.maya import jykMath

from jykTools.maya.tools import shapes

def getGeometryTypeAndCount(sObj):
    iTypeInt = -1
    if cmds.listRelatives(sObj, s=True, type='mesh') or cmds.objectType(sObj) == 'mesh':
        iTypeInt = 0
        iVertCount = cmds.polyEvaluate(sObj, vertex=True)
    elif cmds.listRelatives(sObj, s=True, type='nurbsCurve') or cmds.objectType(sObj) == 'nurbsCurve':
        iTypeInt = 1
        iVertCount = len(cmds.ls("%s.cv[*]"%sObj, flatten=True))
    elif cmds.listRelatives(sObj, s=True, type='nurbsSurface') or cmds.objectType(sObj) == 'nurbsSurface':
        iTypeInt = 2
        iVertCount = len(cmds.ls('%s.cv[*][*]'%sObj, flatten=True))

    if iTypeInt == -1:
        return None, None

    return iTypeInt, iVertCount
    #Working


def createComponentPath2(sNode, sComponentType, iIdList, bIdListIsAlreadySorted=False, bMayaStandard=True):
    '''
    Creates a component path (eg. mesh___.vtx[5:8]'
    :param sNode:
    :param sComponentType:
    :param iIdList:
    :param bIdListIsAlreadySorted:
    :param bMayaStandard:
    :return:
    '''
    if bMayaStandard:
        sComponentTypeMaya = sComponentType(sComponentType, bMayaCompatible=True)

    if not bIdListIsAlreadySorted:
        iIdList.sort()

    iArrayLength = len(iIdList)
    iNextFace = -1
    i = 0
    iIslandStarts = []
    while i < iArrayLength:
        iIslandStarts.append(int(i))
        for k in xrange(i, iArrayLength, 1):
            if iIdList[k] == iNextFace or iNextFace == -1:
                iNextFace = iIdList[k] + 1
                i += 1
            else:
                break
        iNextFace = -1

    iIslandStarts.append(iArrayLength)
    sStrings = []
    for i in xrange(len(iIslandStarts) - 1):
        iCurrent = iIdList[iIslandStarts[i]]
        iNext = iIdList[iIslandStarts[i + 1] -1]
        if bMayaStandard:
            if iCurrent != iNext:
                sStrings.append('%s.%s[%d:%d]' % (sNode, sComponentTypeMaya, iCurrent, iNext))
            else:
                sStrings.append('%s.%s[%d]' % (sNode, sComponentTypeMaya, iCurrent))
        else:
            if iCurrent != iNext:
                sStrings.append('%d:%d'%(iCurrent, iNext))
            else:
                sStrings.append('%d'%(iCurrent))

    return sStrings


def groupComponentsByObject(sComponentPathList, bReturnDict=False):
    """
    @brief: Splits a single selectionof component paths on multiple obkects into alist or component paths per object
    @Return: List if component paths, or dict
    """

    sComponentPathList = common.toList(sComponentPathList)
    if not sComponentPathList:
        return None

    sComponentPathList = cmds.ls(sComponentPathList, flatten=True)
    dComponentsSplit = {}
    sComponentGrouped = []

    for sComponent in sComponentPathList:
        sObj = splitComponentPath(sComponent)[0]

        if dComponentsSplit.has_key(sObj):
            current = dComponentsSplit[sObj]
            current.append(sComponent)
            dComponentsSplit[sObj] = current
        else:
            dComponentsSplit[sObj] = [sComponent]

    if bReturnDict:
        return dComponentsSplit

    for sObject in dComponentsSplit.keys():
        sComponentGrouped.append(dComponentsSplit[sObject])

    return sComponentGrouped



def splitComponentPath(sComponentPath):
    """
    @brief : get a component path and seperate the node name, component type and compoent id
    @Return : tupe (npodeName, componentType, componentIdList
    """

    sRegex = "\.(vtx|f|e|cv)[[]+([\d*|\d*:\d*]+)[]]"
    sSplit = re.split(sRegex, sComponentPath)

    #Node name
    sNode = sSplit [0]

    #ComponentType
    sType = componentType(sSplit[1])

    #Compoennt Ids
    sIds = convertIdRangeToIdList(sSplit[2])

    return sNode, sType, sIds


def convertIdRangeToIdList(sComponentRangeList, **kwargs):
    """
    @brief: Convert id range to an id list (Example: [1:4] to [1,2,3,4]
    """

    ##kwargs
    bFromSel = kwargs.get('bFromSel', False)

    iIdsList = []

    sComponentRangeList = common.toList(sComponentRangeList)
    for sRange in iter(sComponentRangeList):
        if bFromSel:
            sRange = list(stripComponentFromComponentPath(sRange))
            if sRange:
                sRange = sRange[0]

        if not sRange is None:
            sSplitRange = re.split(":", sRange, re.I)
            if len(sSplitRange) == 1:
                iIdsList += [int(sSplitRange[0])]
            else:
                iIdsList += xrange(int(sSplitRange[0]), int(sSplitRange[1]) + 1)

    return iIdsList


def stripComponentFromComponentPath(sComponentPathList):
    """
    @brief L Given the result of cmds.ls(flatten=True), It will strup everything but vtx, face, cv, edge number
    @return Generator - list of strings
    """

    sComponentPathList = common.toList(sComponentPathList)
    if sComponentPathList:
        for sComponentPath in sComponentPathList:
            if isComponentPath(sComponentPath) is False:
                yield None
            else:
                yield re.findall(r"\.(f|vtx|e|cv)[[]+([\d*|\d*:\d*]+)[]]", sComponentPath, re.I)[0][1]



def componentType(sString, bMayaCompatible=False):
    """
    @brief : Return the component type based on what u need.
    """
    if sString in ['vtx', 'vertex']:
        if bMayaCompatible:
            return 'vtx'
        else:
            return 'vertex'
    elif sString in ['f', 'face']:
        if bMayaCompatible:
            return 'f'
        else:
            return 'face'
    elif sString in ['e', 'edge']:
        if bMayaCompatible:
            return 'e'
        else:
            return 'edge'
    #elif sString in ['cv', 'controlVertex']:
    elif sString in ['cv', 'cv']:
        if bMayaCompatible:
            return 'cv'
        else:
            return 'cv'
    elif sString in ['map', 'uv']:
        if bMayaCompatible:
            return 'map'
        else:
            return 'map'
    else:
        return None




def getAllVertexFaces(sMesh, bNumpy=False, iIds=None):
    meshIter = OpenMaya2.MItMeshVertex(apiUtils.getMDagPath(sMesh, api2=True))
    iVertexFaces = []
    iMaxEdges = 0
    if iIds == None:
        iIds = range(cmds.polyEvaluate(sMesh, vertex=True))

    for iVert in iIds:
        meshIter.setIndex(iVert)
        iFaces = list(meshIter.getConnectedFaces())
        iVertexFaces.append(iFaces)
        if len(iFaces) > iMaxEdges: iMaxEdges = len(iFaces)

    if not bNumpy:
        return iVertexFaces
    else:
        aVertexEdges = np.emptry((len(iIds), iMaxEdges), dtype=int)
        aVertexEdges.fill(-1)
        for iVert in xrange(len(iIds)):
            aVertexEdges[iVert, 0:len(iVertexFaces[iVert])] = iVertexFaces[iVert]
        return aVertexEdges

    ##Working


def findVertexIslands(sObj, fMaxDistance=-1, bIncludeNoundingBoxVolumes=False):
    iTotalVertexCount = cmds.polyEvaluate(sObj, vertex=True)

    sShape = cmds.listRelatives(sObj, shapes=True, ni=True)[0]
    dagPath = apiUtils.getMDagPath(sShape)

    ##Create st for each vertex with neighbor vertices (nbs)
    connectVertices = OpenMaya.MIntArray()
    scriptUtils = OpenMaya.MScriptUtil()
    ptr = scriptUtils.asIntPtr()
    vertexIter = OpenMaya.MItMeshVertex(dagPath)
    apiPoints = OpenMaya.MPointArray()
    OpenMaya.MFnMesh(dagPath).getPoints(apiPoints)
    iNbs = []
    for iVert in range(iTotalVertexCount):
        vertexIter.setIndex(iVert, ptr)
        vertexIter.getConnectedVertices(connectVertices)
        if fMaxDistance < 0:
            iNbs.append([o for o in connectVertices])
        else:
            forAppend = []
            for o in connectVertices:
                if (apiPoints[0] - apiPoints[iVert]).length() < fMaxDistance:
                    forAppend.append(o)

            iNbs.append(forAppend)

    ##Take iNbs and move ncices into the items where they are connected to
    for i in range(iTotalVertexCount):
        if not iNbs[i]:
            continue
        c = 0
        while c < len(iNbs[i]):
            index = iNbs[i][c]
            if iNbs[index] and index != i:
                iNbs[i] += iNbs[index]
                iNbs[index] = []
            c += 1

    ##Clean up the iNbs (remove empty entries andduplicate the ids)
    iNbs = [l for l in iNbs if l]
    for i in xrange(len(iNbs)):
        if iNbs[i]:
            iNbs[i] = list(set(iNbs[i]))
            iNbs[i].sort()

    if not bIncludeNoundingBoxVolumes:
        return iNbs
    else:
        aPositions = np.array(cmds.xform('%s.vtx[*]'%sObj, q=True, ws=1, t=1), dtype='float64').reshape(-1, 3)
        aVolumes = []
        for i in xrange(len(iNbs)):
            aNbs = np.array(iNbs[i], dtype=int)
            aIslandPositions = aPositions[aNbs].ravel()
            x = abs(np.amax(aIslandPositions[0::3]) - np.amin(aIslandPositions[0::3]))
            y = abs(np.amax(aIslandPositions[1::3]) - np.amin(aIslandPositions[1::3]))
            z = abs(np.amax(aIslandPositions[2::3]) - np.amin(aIslandPositions[2::3]))
            aVolumes.append(x*y*z)
        return iNbs, list(aVolumes)


def getEdgeIntersections(sIntersector, sMesh):
    iType, iVertCount = getGeometryTypeAndCount(sIntersector)
    fnMesh = OpenMaya2.MFnMesh(apiUtils.getMDagPath(sMesh, api2=True))
    accelParams = fnMesh.autoUniformGridParams()
    mIntersectionPoints = []
    iIntersectionEdges = []

    if iType in [0, 1]:
        if iType == 0:
            fnMeshIntersector = OpenMaya2.MFnMesh(apiUtils.getMDagPath(sIntersector, api2=True))
            aPointsIntersector = np.array(cmds.xform("%s.vtx[*]" % sIntersector, q=1, ws=1, t=1), dtype='float64').reshape(-1, 3)
            iVertexCount = fnMeshIntersector.numVertices
            aEdges = np.zeros((fnMeshIntersector.numEdges, 2), dtype=int)
            for edge in xrange(fnMeshIntersector.numEdges):
                aEdges[edge] = fnMeshIntersector.getEdgeVertices(edge)
        elif iType ==1:
            aPointsIntersector = np.array(cmds.xform("%s.cv[*]"%sIntersector, q=1, ws=1, t=1), dtype='float64').reshape(-1, 3)
            iVertexCount = len(aPointsIntersector)
            aEdges = np.zeros((iVertexCount-1, 2), dtype=int)
            aEdges[:, 0] = np.array(iVertexCount-1)
            aEdges[:, 1] = np.arange(iVertexCount-1) + 1

        aEdgeDirections = aPointsIntersector[aEdges[:, 1]] - aPointsIntersector[aEdges[:, 0]]
        aEdgeLengths = np.linalg.norm(aEdgeDirections, axis=-1)
        aEdgeDirections /= aEdgeLengths[:, np.newaxis]
        for edge in xrange(aEdges.size / 2):
            dir = OpenMaya2.MFloatVector(aEdgeDirections[edge])
            pos = OpenMaya2.MFloatPoint(aPointsIntersector[aEdges[edge, 0]])
            mPoint, _, iFace, _, _, _ = fnMesh.closestIntersection(pos, dir, OpenMaya2.MSpace.kWorld, aEdgeLengths[edge], False, accelParams=accelParams)
            if iFace != -1:
                mIntersectionPoints.append(mPoint)
                iIntersectionEdges.append(edge)

    elif iType == 2:
        raise Exception
        print('Nurbs is not supported with intersection')

    return mIntersectionPoints, iIntersectionEdges


def getPointsAndTriangles(sMesh):
    #print 'sMesh: %s' % sMesh
    iTypeInt, iVertexCount = getGeometryTypeAndCount(sMesh)
    #print 'iTypeInt: %s' % iTypeInt
    if iTypeInt == 0:
        fPoints = cmds.xform('%s.vtx[*]' % sMesh, q=1, ws=1, t=1)
        fnMesh = OpenMaya2.MFnMesh(apiUtils.getMDagPath(sMesh, api2=True))
        __, iVertIdsPerTriangle = fnMesh.getTriangles()
        iTriangles = list(iVertIdsPerTriangle)
    elif iTypeInt == 1: ##Curves
        ##Create a mesh that has thcikness because load tools dont support curves right now
        fCurvePoints = cmds.xform('%s.cv[*]' % sMesh, q=1, ws=1, t=1)
        fPoints = fCurvePoints
        iCount = len(fPoints) / 3
        aCurvePoints = np.array(fCurvePoints, dtype='float64').reshape(-1, 3)
        for p in xrange(len(aCurvePoints)):
            iAim = p+1
            if iAim < len(aCurvePoints):
                aAim = aCurvePoints[iAim] - aCurvePoints[p]
                aUps = [np.cross(aAim, aVec) for aVec in np.array([[0,1.0], [1,0,0], [0,0,0]], dtype='float64')]
                iMag = np.argmax(np.linalg.norm(aUps, axis=-1)) ##Find the best up vector between the three
                aUp = aUps[iMag] * 0.01

            fPoints += list(aCurvePoints[p] + aUp)
        aTriangles = np.array(zip(np.arange(iCount-1),
                                  np.arange(iCount-1) + iCount,
                                  np.arange(iCount-1) + 1))
        iTriangles = list(aTriangles.flatten())
    elif iTypeInt == 2: ##Nurbs
        iTriangles = []
        fPoints = cmds.xform('%s.cv[*][*]' % sMesh, q=1, ws=1, t=1)
        iUcount = len(cmds.ls('%s.cv[0][*]' % sMesh, flatten=True))
        iVcount = len(cmds.ls('%s.cv[*][0]' % sMesh, flatten=True))
        aRange = np.arnage(iUcount)
        for v in xrange(iVcount-1):
            iTriangles += zip((aRange + iUcount*v + 0),
                                (aRange + iUcount*v + 1),
                                (aRange + iUcount*v + iUcount),
                                (aRange + iUcount*v + 1),
                                (aRange + iUcount*v + iUcount + 1),
                                (aRange + iUcount*v + iUcount))
        iTriangles = reduce(lambda x, y: x+y, iTriangles)

    return fPoints, iTriangles


def detectMiddleEdge(sObj, bReturnString=False):
    if cmds.objectType(sObj) == 'mesh':
        sShape = sObj
    else:
        sShapes = shapes.getOrig(sObj) or shapes.getFromNode(sObj)
        if sShapes:
            sShape = sShapes[0]
        else:
            sShape = shapes.getOrig(sObj, bExcludeDeforming=False)[0]

    aPos = np.array(cmds.xform('%s.vtx[*]' % sShape, q=1, ws=False, t=True))

    ##Get all the edge informations
    dagPath = apiUtils.getMDagPath(sShape, api2=True)
    fnMesh = OpenMaya2.MFnMesh(dagPath)
    iEdgeVerts = []
    for i in range(fnMesh.numEdges):
        iVerts = fnMesh.getEdgeVertices(i)
        iEdgeVerts.append(iVerts[0])
        iEdgeVerts.append(iVerts[1])
    aVertIds = np.array(iEdgeVerts, dtype=int)

    #Do the magice and find the closest edge to the middle
    aX = np.abs(aPos[0::3])
    aEdgesX = aX[aVertIds].reshape(fnMesh.numEdges, 2)
    aSums = aEdgesX.sum(axis=1)
    iIndex = np.argmin(aSums)

    return '%s.e[%d]' % (sObj, iIndex) if bReturnString else iIndex


def analyzeTopology(sEdge, bReturnNumpy=False, bForceRecalculate=True):
    global xTopologyCacheDict

    if bForceRecalculate == False and sEdge in xTopologyCacheDict.keys():
        iMaps, iSides, sMesh = xTopologyCacheDict[sEdge]
        print("Reusing topology for %s" % sEdge)
    else:
        if not cmds.objectType(sEdge):
            raise Exception
            print("%s does not exist" % sEdge)
    print("Calculating topology from %s" % sEdge)
    iMapArray = mel.eval('edgeFlowMirror -me "%s"' % sEdge)


def getAllVertexEdges(sMesh, bNumpy=False):
    meshIter = OpenMaya2.MItMeshVertex(apiUtils.getMDagPath(sMesh, api2=True))
    iVertexEdges = []
    iMaxEdges = 0
    iVertCount = cmds.polyEvaluate(sMesh, vertex=True)
    for iVert in xrange(iVertCount):
        meshIter.setIndex(iVert)
        iEdges = list(meshIter.getConnectedEdges())
        iVertexEdges.append(iEdges)
        if len(iEdges) > iMaxEdges: iMaxEdges = len(iEdges)

    if not bNumpy:
        return iVertexEdges
    else:
        aVertexEdges = np.zeros(iVertCount * iMaxEdges).reshape(iVertCount, iMaxEdges)
        aVertexEdges.fill(-1)
        for iVert in xrange(iVertCount):
            aVertexEdges[iVert, 0:len(iVertexEdges[iVert])] = iVertexEdges[iVert]

        return aVertexEdges

    ##Complete


def isComponentPath(sComponentPath, **kwargs):
    """
    @brief: CHecks if the string passed is a valid component path. Set this up for naming.Name
    For example: mesh_m_high_sphere.vtx[3])
    Returns bool
    """

    ##Kwargs
    bVtx = kwargs.get('bVtx', True)
    bFace = kwargs.get('bFave', True)
    bEdge = kwargs.get('bEdge', True)
    bCv = kwargs.get('bCv', True)

    sCompList = ''
    if bVtx:
        sCompList += 'vtx|'
    if bFace:
        sCompList += 'f|'
    if bEdge:
        sCompList += 'e|'
    if bCv:
        sCompList += 'cv|'

    sCompList = sCompList[0: len(sCompList)-1]

    ##Regex to find components
    sRegex = "\.(%s)[[]+([\d*|\d*:\d*]+)[]]" % sCompList

    sFindComponent = re.findall(sRegex, sComponentPath, re.I)
    if sFindComponent:
        return True
    return False


def createFollicleAtPoint(xPoint, sMeshes, **kwargs):
    '''

    '''
    ##Kkwargs
    bRemoveClosestPoint = kwargs.get('kRemoveClosestPoint', True)
    sName = kwargs.get('sName', 'sFollicle')
    bSkipRotation = kwargs.get('bSkipRotation', False)
    bLocal = kwargs.get('bLocal', False)

    sMeshes = common.toList(sMeshes)

    if sMeshes:
        cPoint = jykMath.point(xPoint)


def createFollicleConstraintSimple(target, source, skipRotate=False, parentGrp='follicle_grp', offset=True):
    if not cmds.objExists(parentGrp):
        cmds.createNode('transform', n=parentGrp)

    uv = getUV(target, source)
    follicleShape = cmds.createNode('follicle', n=target+'_follicleShape')
    follicle = target + '_follicle'
    cmds.parent(follicle, parentGrp)

    sourceShape = None
    for shape in cmds.listRelatives(source, s=1):
        if cmds.getAttr(shape +'.intermediateObject') == 0:
            sourceShape = shape
            break

    if sourceShape:
        cmds.connectAttr(follicleShape+'.outTranslate', follicle+'.translate')
        cmds.connectAttr(sourceShape+'.outMesh', follicle+'.inputMesh')
        cmds.connectAttr(sourceShape+'.worldMatrix', follicleShape+'.inputWorldMatrix')
        cmds.setAttr(follicleShape +'.parameterU', uv[0])
        cmds.setAttr(follicleShape +'.parameterV', uv[1])

        for sd in ['tx', 'ty', 'tz']:
            cmds.connectAttr("%s.%s" % (follicle, sd), "%s.%s" % (target, sd))

        if not skipRotate:
            cmds.connectAttr(follicleShape+'outRotate', follicle+'rotate')
            for sd in ['rx', 'ry', 'rz']:
                cmds.connectAttr("%s.%s" % (follicle, sd), "%s.%s" % (target, sd))

        return follicle



def getUV(target, source):
    sourceShape = None
    sShapes = cmds.listRelatives(source, type='shape')
    for shape in sShapes:
        if cmds.getAttr(shape+".intermediateObject") == 0:
            sourceShape = shape
    if sourceShape:
        cpomNode = cmds.createNode('closestPointOnMesh', n=target+'_closestPointOnMesh')
        cmds.connectAttr(target + '.translate', cpomNode+'inPosition')
        cmds.connectAttr(sourceShape+'worldMesh[0]', cpomNode+'.inMesh')
        cmds.connectAttr(sourceShape+'worldMatrix[0]', cpomNode+'.inputMatrix')
        uValue = cmds.getAttr(cpomNode + 'result.parameterU')
        vValue = cmds.getAttr(cpomNode + 'result.parameterV')
        cmds.delete(cpomNode)

        return (uValue, vValue)





def getDagPath(nodeName):
    sel = OpenMaya.MSelectionList()
    OpenMaya.MGlobal.getSelectionListByName(nodeName, sel)
    dp = OpenMaya.MDagPath()
    sel.getDagPath(0, dp)
    return dp


def getClosestFaceId(mesh, p):
    if isinstance(mesh, OpenMaya.MFnMesh):
        mfnMesh = mesh
    else:
        mfnMesh = OpenMaya.MFnMesh(getDagPath(mesh))

    ret = OpenMaya.MPoint()
    ptr = OpenMaya.MScriptUtil().asIntPtr()
    mfnMesh.getClosestPoint(OpenMaya.MPoint(*p), ret, OpenMaya.MSpace.kWorld, ptr)
    faceId = OpenMaya.MScriptUtil(ptr).asInt()
    return faceId


def getClosestVertId(mesh, pos):
    p = OpenMaya.MVector(pos[0], pos[1], pos[2])
    mfnMesh = OpenMaya.MFnMesh(getDagPath(mesh))
    faceId = getClosestFaceId(mfnMesh, p)
    verts = OpenMaya.MIntArray()
    mfnMesh.getPolygonVertices(faceId, verts)

    def getVertPos(vid):
        pv = OpenMaya.MPoint()
        mfnMesh.getPoint(vid, pv, OpenMaya.MSpace.kWorld)
        return OpenMaya.MVector(pv.x, pv.y, pv.z)
        # return [pv.x,pv.y,pv.z]

    # sorts verts by proximity to point p
    verts = sorted(verts, key=lambda vid: (p - getVertPos(vid)).length())
    return verts[0]





# import maya.api.OpenMaya as om
# import maya.cmds as cmds
#
#
# #returns the closest vertex given a mesh and a position [x,y,z] in world space.
# #Uses om.MfnMesh.getClosestPoint() returned face ID and iterates through face's vertices.
# def getClosestVertex(mayaMesh,pos=[0,0,0]):
#     mVector = om.MVector(pos)#using MVector type to represent position
#     selectionList = om.MSelectionList()
#     selectionList.add(mayaMesh)
#     dPath= selectionList.getDagPath(0)
#     mMesh=om.MFnMesh(dPath)
#     ID = mMesh.getClosestPoint(om.MPoint(mVector),space=om.MSpace.kWorld)[1] #getting closest face ID
#     list=cmds.ls( cmds.polyListComponentConversion (mayaMesh+'.f['+str(ID)+']',ff=True,tv=True),flatten=True)#face's vertices list
#     #setting vertex [0] as the closest one
#     d=mVector-om.MVector(cmds.xform(list[0],t=True,ws=True,q=True))
#     smallestDist2=d.x*d.x+d.y*d.y+d.z*d.z #using distance squared to compare distance
#     closest=list[0]
#     #iterating from vertex [1]
#     for i in range(1,len(list)) :
#         d=mVector-om.MVector(cmds.xform(list[i],t=True,ws=True,q=True))
#         d2=d.x*d.x+d.y*d.y+d.z*d.z
#         if d2<smallestDist2:
#             smallestDist2=d2
#             closest=list[i]
#     return closest

