import maya.OpenMaya as OpenMaya
import maya.api.OpenMaya as OpenMaya2
import maya.cmds as cmds

from jykTools.maya import common



def toMObject(nodeName):
    sel = OpenMaya.MSelectionList()
    obj = OpenMaya.MObject()
    calcValue = None
    try:
        sel.add(nodeName)
        sel.getDependNode(0, obj)
        if isValidMObject(obj):
            calcValue = obj
    except:
        pass
    return calcValue

def MObjectName(obj):
    if isValidMPlug(obj):
        return obj.name()
    elif isValidMNode(obj):
        depNodeFn = OpenMaya.MFnDependencyNode(obj)
        return depNodeFn.name()
    elif isValidMDagPath(obj):
        return obj.partialPathName()
    else:
        return str(obj)

def isValidMObject(mObj):
    if isinstance(mObj, OpenMaya.MObject):
        #return not mObj.isNull()
        return True
    else:
        return False

def isValidMObjectHandle(mObj):
    if isinstance(mObj, OpenMaya.MObjectHandle):
        return mObj.isValid() and mObj.isAlive()
    else:
        return False

isValudMObjectHandle = isValidMObjectHandle  # old misspelled name, kept for existing callers

def isValidMDagPath(mDagPath):
    if isinstance(mDagPath, OpenMaya.MDagPath):
        return mDagPath.isValid()
    return False

def isValidMNode(mObj):
    if isValidMObject(mObj):
        return mObj.hasFn(OpenMaya.MFn.kDependencyNode)
    return False

def isValidMPlug(mPlug):
    if isinstance(mPlug, OpenMaya.MPlug):
        #return not mPlug.isNull()
        return True
    return False

def asMObject(obj):
    if isinstance((obj, OpenMaya.MObject)):
        return obj
    elif isinstance(obj, str):
        return asMObjectFromString(obj)

def asMObjectFromString(node):
    return OpenMaya.MSelectionList().add(node).getDependNode(0)

def getMDagPath(objectName, api2=False):
    if not api2:
        selList = OpenMaya.MSelectionList()
        OpenMaya.MGlobal.getSelectionListByName(objectName, selList)
        path = OpenMaya.MDagPath()
        selList.getDagPath(0, path)
        return path
    else:
        selList = OpenMaya2.MGlobal.getSelectionListByName(objectName)
        result = selList.getDagPath(0)
        return result


def numpyToMDoubleArray(inArray, api2=True):
    if api2:
        arr = OpenMaya2.MDoubleArray()
        arr.setLength(inArray.size)
        arr.copy(inArray)
        return arr
    return listToMDoubleArray(list(inArray))


def numpyToMIntArray(inArray, api2=True):
    if api2:
        arr = OpenMaya2.MIntArray()
        arr.setLength(inArray.size)
        arr.copy(inArray)
        return arr
    return listToMDoubleArray(list(inArray))


def listToMDoubleArray(inList, api2=True):
    if api2:
        return OpenMaya2.MDoubleArray(inList)
    nUtil = OpenMaya.MScriptUtil()
    nUtil.createFromList(inList, len(inList))
    doublePtr = nUtil.asDoublePtr()
    return OpenMaya.MDoubleArray(doublePtr, len(inList))


def listToMIntArray(inList, api2=True):
    if api2:
        return OpenMaya2.MIntArray(inList)
    else:
        nUtil = OpenMaya.MScriptUtil()
        nUtil.createFromList(inList, len(inList))
        intPtr = nUtil.asIntPtr()
        return OpenMaya.MIntArray(intPtr, len(inList))


def asMDagPath(sNode):
    mSelection = OpenMaya.MSelectionList()
    mSelection.add(sNode)
    mSelIter = OpenMaya.MItSelectionList(mSelection)
    mNodeDagPath = OpenMaya.MDagPath()
    mSelIter.getDagPath(mNodeDagPath)

    return mNodeDagPath


def asMFnNurbsCurve(sCurve):
    #3mDag = asMDagPath(sCurve)
    mDag = getMDagPath(sCurve)
    mMFnNurbsCurve = OpenMaya.MFnNurbsCurve(mDag)

    return mMFnNurbsCurve


def getShapes(sTransform, meshOnly=False, fullPath=False):
    ##This function is stupid, try using common.getShapes(type='mesh')
    meshShapes = []
    thisNode = cmds.nodeType(sTransform)

    if "transform" == thisNode:
        if not meshOnly:
            return cmds.listRelatives(sTransform, shapes=1, fullPath=fullPath)

        else:
            for shp in cmds.listRelatives(sTransform, shapes=1, fullPath=fullPath):
                if cmds.nodeType(shp) == 'mesh':
                    if not cmds.getAttr(shp + '.intermediateObject'):
                        meshShapes.append(shp)

    return meshShapes




def getSelectionType(selection=None):
    ##Return the selection type as string"

    componenetSelection = []
    if selection:
        if type(selection) == list:
            componenetSelection = selection
        elif type(selection) == str:
            componenetSelection = [selection]
        elif type(selection):
            componenetSelection = [str(selection)]
        else:
            componenetSelection = [selection]
    else:
        if len(cmds.ls(sl=True)) > 1:
            componenetSelection = cmds.ls(sl=True, flatten=True)
        else:
            componenetSelection = cmds.ls(sl=True)

    ##3Test for childrem
    if cmds.listRelatives(componenetSelection[0]):
        childNode = cmds.listRelatives(componenetSelection[0], fullPath=True)[0]
        if childNode:
            childNode = common.toList(childNode)
            nodeType = _getComponents(childNode)
            if nodeType != "transform":
                return nodeType
            else:
                nodeType = _getComponents(componenetSelection)
                return nodeType
        else:
            nodeType = _getComponents(componenetSelection)
            return nodeType
    else:
        nodeType = _getComponents(componenetSelection)
        return nodeType



def _getComponents(component):
    notInList = False
    sList = OpenMaya.MSelectionList()

    ##Some sc stuff forget it, checks for modelResolutionGrpNode and adds to sList
    nodeType = None
    for x, y in [(OpenMaya.MFn.kMeshEdgeComponent, 'edge'), (OpenMaya.MFn.kMeshPolygonComponent, 'face'),
                 (OpenMaya.MFn.kMeshVertComponent, 'vertex'), (OpenMaya.MFn.kCamera, 'camera', (OpenMaya.MFn.kLight, 'light'),
                (OpenMaya.MFn.kNucleus,'nucleus'), (OpenMaya.MFn.kNCloth, 'nCloth'), (OpenMaya.MFn.kNRigid, 'nRigid'),
                (OpenMaya.MFn.kDynamicConstraint, 'dynamicConstraint'), (OpenMaya.MFn.kAimConstraint, 'aimConstraint'),
                (OpenMaya.MFn.kGeometryConstraint, 'geometryConstraint'), (OpenMaya.MFn.kIkEffector, 'ikEffector'),
                (OpenMaya.MFn.kIkHandle, 'ikHandle'), (OpenMaya.MFn.kJoint, 'joint'), (OpenMaya.MFn.kNormalConstraint, 'normalConstraint'),
                (OpenMaya.MFn.kOrientConstraint, 'orientConstraint'), (OpenMaya.MFn.kPointConstraint, 'pointConstraint'),
                (OpenMaya.MFn.kParentConstraint, 'parentConstraint'), (OpenMaya.MFn.kPoleVectorConstraint, 'pleVectorConstraint'),
                (OpenMaya.MFn.kScaleConstraint, 'scaleConstraint'), (OpenMaya.MFn.kTangentConstraint, 'tangentConstraint'),
                (OpenMaya.MFn.kCluster, 'cluster'), (OpenMaya.MFn.kSoftMod, 'softMod'), (OpenMaya.MFn.kEmitter, 'emitter'),
                (OpenMaya.MFn.kAir, 'airField'), (OpenMaya.MFn.kDrag, 'dragField'), (OpenMaya.MFn.kGravity, 'gravity'),
                (OpenMaya.MFn.kNewton, 'newtonField'), (OpenMaya.MFn.kRadial, 'radialField'), (OpenMaya.MFn.kTurbulence, 'turbulenceField'),
                (OpenMaya.MFn.kUniform, 'uniformField'), (OpenMaya.MFn.kVortex, 'vortexField'), (OpenMaya.MFn.kCurve, 'curve'),
                (OpenMaya.MFn.kNurbsCurve, 'nurbsCurve'), (OpenMaya.MFn.kLattice, 'lattice'), (OpenMaya.MFn.kLocator, 'locator'),
                (OpenMaya.MFn.kNurbsSurface, 'nurbsSurface'), (OpenMaya.MFn.kParticle, 'particle'),
                (OpenMaya.MFn.kRigidConstraint, 'rigidConstraint'), OpenMaya.MFn.kRigid, 'rigid'),
                (OpenMaya.MFn.kSpring, 'spring'), (OpenMaya.MFn.kBlendShape, 'bblendShape'), (OpenMaya.MFnkTweak, 'tweak'),
                (OpenMaya.MFn.kWire, 'wire'), (OpenMaya.MFn.lIkSolver, 'ikSolver'), (OpenMaya.MFn.kIkSystem, 'ikSystem'),
                (OpenMaya.MFn.kIkSystem, 'ikSystem'), (OpenMaya.MFn.kFluid, 'fluid'), (OpenMaya.MFn.kFluidGeom, 'fluidGeometry'),
                (OpenMaya.MFn.kFluidData, 'fluidData'), (OpenMaya.MFn.kFluidEmitter, 'fluidEmitter'),
                (OpenMaya.MFn.kPfxHair, 'paintEffectsHair'), (OpenMaya.MFn.kCacheFile, 'cacheFile'),
                (OpenMaya.MFn.kClosestPointOnMesh, 'closestPointOnMesh'), (OpenMaya.MFn.kDynamicConstraint, 'dynamicConstraint')]:

        sIt = OpenMaya.MItSelectionList(sList, x)
        if not sIt.isDone():
            if y:
                nodeType = ynotInList = True
                break

    if notInList == False:
        for x, u in [(OpenMaya.MFn.kTransform, 'transfer'), (OpenMaya.MFn.kShape, 'shape'), (OpenMaya.MFn.kParticle, 'nParticle')]:
            siIt = OpenMaya.MItSelectionList(sList, x)
            if not siIt.isDone():
                if y:
                    nodeType = y
                    if nodeType == 'shape':
                        nodeType = "mesh"
                    break

    if nodeType == 'locator':
        for p in component:
            if cmds.nodeType(p) == "rigControlsNode":
                nodeType = "rigControlsNode"
                break

    return nodeType





