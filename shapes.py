

import maya.cmds as cmds

from jykTools.maya import common

def getOrigOrMesh(sMesh, bTryOrigShape=False):
    if cmds.objectType(sMesh) != 'transform':
        sMesh = cmds.listRelatives(sMesh, p=1)[0]

    if bTryOrigShape:
        sOrigs = getOrig(sMesh)
        if sOrigs:
            return sOrigs[0]
        else:
            cmds.warning("There is no orig mesh, using %s" % sMesh)
            return sMesh
    else:
        return sMesh
    ##Working!!


def getOrig(sNode, bExcludeDeforming=True, bLongName=False):
    '''
    Returns the original shapes for a given node
    :param sNode:
    :param bExcludeDeforming:
    :param bLongName:
    :return: List - Names of the shapes
    '''

    sAllShapes = cmds.listRelatives(sNode, ni=False, s=True, f=bLongName)

    sShapes = getFromNode(sNode)
    if sShapes is None:
        return None
    else:
        sIntermediateShapes = list(set(sAllShapes).difference(sShapes))

        ##Make sure the shape has no history itself
        if sIntermediateShapes:
            if bExcludeDeforming:
                vRemoveThese = []
                for sIntShep in sIntermediateShapes:
                    if cmds.listHistory(sIntShep)[1:]:
                        vRemoveThese.append(sIntShep)

                for sIntShep in vRemoveThese:
                    sIntermediateShapes.remove(sIntShep)
                return sIntermediateShapes
        else:
            return None
    ##Working!!

def getFromNode(sNode, bExcludeMuscle=True, **kwargs):
    '''
    Get the shapes under a given transform
    :param sNode:
    :param ExcludeMuscle: cMuscle??
    :param kwargs:
    :return:
    '''
    dKwargs = kwargs
    dKwargs['noIntermediate'] = kwargs.get('noIntermediate', True)
    dKwargs['shapes'] = kwargs.get('shapes', True)

    sShapes = cmds.listRelatives(sNode, **dKwargs)
    if dKwargs.has_key('f'):
        dKwargs.pop('f', None)
    sShapesFullPath = cmds.listRelatives(sNode, f=True, **dKwargs)
    if sShapes:
        ##99% of the time we don no want these returned
        if bExcludeMuscle:
            for i, sShape in enumerate(sShapesFullPath):
                if cmds.nodeType(sShape) == 'cMuscleObject':
                    sShapes.pop(i)
            return sShapes
        else:
            return None
    else:
        cmds.warning("[shapes.getFromNode] Cannot get shapes, the node %s is not valid." % sNode)
        return None


def transferToTransform(sMaster, sTargets=[], nodeType='nurbsCurve'):
    addToTransform(sMaster, sTargets, deleteTransform=False)

    removeFromTransform(sMaster, nodeType)



def addToTransform(sMaster=None, sTargets=[], deleteTransform=False):
    if not sMaster:
        sels = cmds.ls(sl=1)
        sMaster = sels[0]
        sTargets = sels[1:]

    if 'shape' in cmds.nodeType(sMaster, inherited=True):
        sShape = sMaster
    else:
        sShape = common.getShapes(sMaster, bFullPath=True)[0]

    sTargets = common.toList(sTargets)
    for each in sTargets:
        cmds.parent(sShape, each, shape=True, add=True)

    if deleteTransform:
        cmds.delete(sMaster)



def removeFromTransform(sNodes=[], nodeType='nurbsCurve'):
    sNodes = common.toList(sNodes)

    for x in sNodes:
        #xShapes = cmds.listRelatives(x, s=1, ni=True)
        xShapes = common.getShapes(x, bFullPath=True)
        if not xShapes:
            continue
        tmp = cmds.createNode('transform')
        for shp in xShapes:
            if nodeType in cmds.nodeType(shp, inherited=1):
                cmds.parent(shp, tmp, s=1)

        cmds.delete(tmp)





