__author__ = 'Jeremy'

pluginPath = "H:/pipeline/misc/jeremy.yeokhoo/maya/2018-x64/plugins/"




import maya.cmds as cmds


from jykTools.maya import common

def getDeformersFromShape(sShape, sFilterList=None, bDeformerNamesOnly=False):
    '''
    Get a list of every deformer on the given geo shape
    returns list of tuple (deformerName, defprmerType)

    '''


    if not sFilterList is None:
        sFilterList = common.toList(sFilterList)

    sTransform = common.getParent(sShape)
    if sTransform:
        sHistory = cmds.listHistory(sTransform)
        if sHistory:
            for sNode in iter(sHistory):
                if cmds.nodeType(sNode, inherited=True)[0] == 'geometryFilter':
                    sNodeType = cmds.objectType(sNode)
                    if sFilterList is None:
                        if bDeformerNamesOnly is False:
                            yield (sNode, sNodeType)
                        else:
                            yield sNode
                    elif sNodeType in sFilterList:
                        if bDeformerNamesOnly is False:
                            yield (sNode, sNodeType)
                        else:
                            yield sNode


def insertDeformerBefore(sDeformer, sDeformersAfter):
    print("Re-ordering top: ", sDeformer, sDeformersAfter)

    sShape = cmds.deformer(sDeformer, q=True, g=True)[0]
    sAllDeformers = [sNode for sNode in cmds.listHistory(sShape) if 'geometryFilter' in cmds.nodeType(sNode, inherited=True)]
    sDeformers = [sDef for sDef in sAllDeformers if sShape in cmds.deformer(sDef, q=True, g=True)]

    for sAfter in sDeformersAfter:
        #print sAfter, sDeformers
        if sAfter in sDeformers:
            print("Reordering: ", sAfter, sDeformer, sShape)
            cmds.reorderDeformers(sAfter, sDeformer, sShape)
            return

    ##Complete


def getDeformersAfterInHistory(sDeformer, sIgnoreTypes=[]):
    sShape = cmds.deformer(sDeformer, q=True, g=True)[0]
    sAllDeformers = [sn for sn in cmds.listHistory(sShape) if 'geometryFilter' in cmds.nodeType(sn, inherited=True)]
    sShapeDeformers = [sd for sd in sAllDeformers if sShape in (cmds.deformer(sd, q=1, g=1) or [])]
    sDeformers = [sd for sd in sShapeDeformers if cmds.objectType(sd) not in sIgnoreTypes]

    if sDeformer in sDeformers:
        iIndex = sDeformers.index(sDeformer)
        sAfters = sDeformers[:iIndex]
        sAfters.reverse()
        return sAfters
    else:
        return []


def setupKdWrap(driverMesh, drivenMesh):

    ##Installing plugin
    if not cmds.pluginInfo('kdWrap.mll', loaded=1, q=1):
        try:
            sKdPluginPath = "%skdWrap.mll" % pluginPath
            cmds.loadPlugin(sKdPluginPath)
        except:
            cmds.error("Error, kdWrap does not exisit")
            return False


    ##Applying defomer
    cmds.select(driverMesh, r=1)
    kdWrapDeformer = cmds.deformer(drivenMesh, type="kdWrap")[0]
    dvrMshShape = common.getShapes(driverMesh)[0]

    cmds.connectAttr('%s.worldMesh[0]'%dvrMshShape, '%s.driverMeshObject' % kdWrapDeformer, f=1)
    try:
        cmds.connectAttr('%s.worldMatrix[0]'%driverMesh, '%s.driverMatrix' % kdWrapDeformer, f=1)
    except:
        cmds.connectAttr('%s.matrix[0]'%driverMesh, '%s.driverMatrix' % kdWrapDeformer, f=1)

    return True






