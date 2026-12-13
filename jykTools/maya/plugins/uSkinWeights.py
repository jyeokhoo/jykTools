__author__ = 'Jeremy'

import maya.OpenMayaMPx as OpenMayaMPx
import maya.OpenMaya as OpenMaya
import maya.api.OpenMaya as OpenMaya2
import maya.api.OpenMayaAnim as OpenMayaAnim2

import maya.cmds as cmds

from jykTools.maya.api import apiUtils
from jykTools.maya.tools import deformers
from jykTools.maya.tools import geometry


import sys
import ctypes
import numpy as np

kPluginCmdName = 'uSkinWeights'

kMeshFlag = '-m'
kMeshFlagLong = '-mesh'
kInfluenceCountFlag = '-ic'
kInfluenceCountFlagLong = '-influencesCount'
kWeightsFlag = '-wi'
kWeightsFlagLong = '-weightsId'
kBlendWeightsFlag = '-bwi'
kBlendWeightsFlagLong = '-blendWeightsId'

kVertsFlag = '-vi'
kVertsFlagLong = '-verticesId'
kIgnoreUndoFlag = '-iu'
kIgnoreUndoFlagLong = '-ignoreUndo'

class uSkinWeightsCommand(OpenMayaMPx.MPxCommand):

    def __init__(self):
        OpenMayaMPx.MPxCommand.__init__(self)

    def maya_useNewAPI(self):
        pass

    def doIt(self, args):
        syntax = OpenMaya.MSyntax()
        syntax.addFlag(kMeshFlag, kMeshFlagLong, OpenMaya.MSyntax.kString)
        syntax.addFlag(kInfluenceCountFlag, kInfluenceCountFlagLong, OpenMaya.MSyntax.kLong)
        syntax.addFlag(kWeightsFlag, kWeightsFlagLong, OpenMaya.MSyntax.kString)
        syntax.addFlag(kBlendWeightsFlag, kBlendWeightsFlagLong, OpenMaya.MSyntax.kString)
        syntax.addFlag(kVertsFlag, kVertsFlagLong, OpenMaya.MSyntax.kString)
        syntax.addFlag(kIgnoreUndoFlag, kIgnoreUndoFlagLong, OpenMaya.MSyntax.kBoolean)
        argData = OpenMaya.MArgDatabase(syntax, args)
        if not argData.isFlagSet(kMeshFlag):
            raise Exception #, 'Mesh needs to be specified (-m )'
        if not argData.isFlagSet(kWeightsFlag):
            raise Exception #, 'Weights ID needs to be specified (-wi)'
        if not argData.isFlagSet(kInfluenceCountFlag):
            raise Exception #, 'Influence count needs to be specified (-ic)'
        self.bIgnoreUndo = False
        if argData.isFlagSet(kIgnoreUndoFlag):
            self.bIgnoreUndo = argData.flagArgumentBool(kIgnoreUndoFlag, 0)

        sMesh = argData.flagArgumentString(kMeshFlag, 0)
        iInfCount = argData.flagArgumentInt(kInfluenceCountFlag, 0)

        iWeightsId = int(argData.flagArgumentString(kWeightsFlag, 0))
        self.dWeights = ctypes.cast(iWeightsId, ctypes.py_object).value

        if argData.isFlagSet(kVertsFlag):
            iIdsId = int(argData.flagArgumentString(kVertsFlag, 0))
            iIds = ctypes.cast(iIdsId, ctypes.py_object).value
        else:
            iIds = None

        self.dBlendWeights = None
        if argData.isFlagSet(kBlendWeightsFlag):
            sBlendWeightsId = argData.flagArgumentString(kBlendWeightsFlag, 0)
            if len(sBlendWeightsId):
                iBlendWeightsId = int(sBlendWeightsId)
                self.dBlendWeights = ctypes.cast(iBlendWeightsId, ctypes.py_object).value

        sShape = cmds.listRelatives(sMesh, shapes=True, ni=True)[0]
        self.dagShape = apiUtils.getMDagPath(sShape, api2=True)
        sSkinCluster = next(deformers.getDeformersFromShape(sShape, sFilterList=['skinCluster'], bDeformerNamesOnly=True))

        selectionList = OpenMaya2.MGlobal.getSelectionListByName(sSkinCluster)
        self.fnSkinCluster = OpenMayaAnim2.MFnSkinCluster(selectionList.getDependNode(0))

        iTypeInt, iVertCount = geometry.getGeometryTypeAndCount(sMesh)
        if iTypeInt == 0:
            fnVtxComp = OpenMaya2.MFnSingleIndexedComponent()
            self.vtxComponents = fnVtxComp.create(OpenMaya2.MFn.kMeshVertComponent)
            if not iIds:
                iIds = range(iVertCount)

            for i in iIds:
                fnVtxComp.addElement(i)
        elif iTypeInt == 1:
            fnVtxComp = OpenMaya2.MFnSingleIndexedComponent()
            self.vtxComponents = fnVtxComp.create(OpenMaya2.MFn.kCurveCVComponent)
            if not iIds:
                iIds = range(iVertCount)
            for i in iIds:
                fnVtxComp.addElement(i)
        elif iTypeInt == 2:
            fnVtxComp = OpenMaya2.MFnDoubleIndexedComponent()
            self.vtxComponents = fnVtxComp.create(OpenMaya2.MFn.kSurfaceCVComponent)
            if not iIds:
                iIds = range(iVertCount)
            for id in iIds:
                uLength = len(cmds.ls('%s.cv[*][0]' % sMesh, flatten=True))
                vLength = len(cmds.ls('%s.cv[0][*]' % sMesh, flatten=True))
                fnVtxComp.addElement(id % uLength, id/uLength)

        self.influenceIndices = apiUtils.numpyToMIntArray(np.arange(iInfCount, dtype=int), api2=True)

        return self.redoIt()

    def redoIt(self):
        if not self.bIgnoreUndo and cmds.undoInfo(q=True, st=True):
            self.oldWeights = self.fnSkinCluster.setWeights(self.dagShape, self.vtxComponents, self.influenceIndices, self.dWeights, normalize=True, returnOldWeights=True)
        else:
            self.fnSkinCluster.setWeights(self.dagShape, self.vtxComponents, self.influenceIndices, self.dWeights, normalize=True, returnOldWeights=False)
            self.oldWeights = None

        if self.dBlendWeights:
            self.oldBlendWeights = self.fnSkinCluster.setBlendWeights(self.dagShape, self.vtxComponents, self.dBlendWeights)
        return True

    def undoIt(self):
        if self.oldWeights != None:
            self.fnSkinCluster.setWeights(self.dagShape, self.vtxComponents, self.influenceIndices, self.oldWeights, 0)
        return True

    def isRedoable(self):
        return True

    def isUndoable(self):
        return True

def cmdCreator():
    return OpenMayaMPx.asMPxPtr(uSkinWeightsCommand() )

def initializePlugin(mobject):
    mplugin = OpenMayaMPx.MFnPlugin(mobject, "Unkown", "1.0", "Any")
    try:
        mplugin.registerCommand(kPluginCmdName, cmdCreator)
    except:
        raise RuntimeError("Failed to register command: %s" % kPluginCmdName)

def uninitializePlugin(mobject):
    mplugin = OpenMayaMPx.MFnPlugin(mobject)
    try:
        mplugin.deregisterCommand(kPluginCmdName)
    except:
        raise RuntimeError("Failed to unregister command: %s" % kPluginCmdName)





