#__author__ = 'jyeokhoo'
import math as math

import maya.OpenMaya as OpenMaya
import maya.api.OpenMaya as api
import maya.cmds as cmds

from jykTools.maya import common



sDefaultRotOrder = 'xyz'

def getMiddlePointofvector(posA, posB):
    ##posA= cmds.xform(locA, q=1, t=1, ws=1)
    ##posB= cmds.xform(locB, q=1, t=1, ws=1)

    ##posA= cmds.xform('pPlane1.vtx[0]', q=1, t=1, ws=1)
    ##posB= cmds.xform('pPlane1.vtx[2]', q=1, t=1, ws=1)

    vecA = OpenMaya.MVector(posA[0],posA[1], posA[2])
    vecB = OpenMaya.MVector(posB[0],posB[1], posB[2])

    result = vecB + (vecA - vecB)/2
    return result.x, result.y, result.z




def getNormalofFace(face):
    '''
    :param face: a face component path, e.g. 'pPlane1.f[0]'
    '''
    ##get the face's first three vertices
    sVerts = cmds.ls(cmds.polyListComponentConversion(face, ff=True, tv=True), flatten=True)
    if len(sVerts) < 3:
        raise ValueError("%s does not resolve to a face with at least 3 vertices" % face)
    posA= cmds.xform(sVerts[0], q=1, t=1, ws=1)
    posB= cmds.xform(sVerts[1], q=1, t=1, ws=1)
    posC= cmds.xform(sVerts[2], q=1, t=1, ws=1)

    vecA= OpenMaya.MVector(posA[0],posA[1], posA[2])
    vecB= OpenMaya.MVector(posB[0],posB[1], posB[2])
    vecC= OpenMaya.MVector(posC[0],posC[1], posC[2])

    C= getMiddlePointofvector(posA, posC)

    AB= vecA - vecB
    BC= vecB - vecC
    newVec= AB.normal() ^ BC.normal() ##Cross product, gets perpendicular vector
    result= C - newVec
    ##C= (vecA + D.normal())

    return result


# def dotProudctStuff():
#     dot = vecA.normal() * vecB.normal()
#
#     loc= cmds.spaceLocator()[0]
#     cmds.xform(loc, ws=1, t=(C.x, C.y, C.z), a=1)



def getBarycentricCoords(A, B, C, P):
    normal = (B-A) ^ (C-A)
    area = normal.length()

    ##Compute a
    CP= C - P
    areaPBC= ((B-P)^CP).length()
    a= areaPBC/areaPBC
    if a < 0.0 or a > 1.0:
        return None

    ##Compute b
    areaPCA = (CP ^ (A - P)).length()
    b= areaPCA/area
    if b < 0.0 or b > 1.0:
        return None

    ##Compute c
    c= 1.0 - a - b
    if b < 0.0 or b > 1.0:
        return None

    return a, b, c




##########################################################################################################################
##
##
##
### MATRICES

def getMatrix(node):
    '''
    Gets the world matrix of an object based on name.
    '''

    selection = api.MSelectionList()
    matrixObject = api.MObject()


    selection.add(node)
    MObjectA = selection.getDependNode(0)

    #Dependency node so we can get the worldMatrix attribute
    fnThisNode = api.MFnDependencyNode(MObjectA)

    #Get it's world matrix plug
    worldMatrixAttr = fnThisNode.attribute("worldMatrix")

    #Getting mPlug by plugging in our MObject and attribute
    matrixPlug = api.MPlug(MObjectA, worldMatrixAttr)
    matrixPlug = matrixPlug.elementByLogicalIndex(0)

    #Get matrix plug as MObject so we can get it's data.
    matrixObject = matrixPlug.asMObject()

    #Finally get the data
    worldMatrixData = api.MFnMatrixData(matrixObject)
    worldMatrix= worldMatrixData.matrix()

    return worldMatrix


def decompMatrix(node, matrix):
    '''
    Decomposes a MMatrix in new api. Returns an list of translation,rotation,scale in world space.
    '''
    rotOrder = cmds.getAttr('{}.rotateOrder'.format(node))

    mTransformMtx= api.MTransformationMatrix(matrix)
    trans = mTransformMtx.translation(OpenMaya.MSpace.kWorld)
    eulerRot = mTransformMtx.rotation()
    #Reorder rotation order based on ctrl.
    eulerRot.reorderIt(rotOrder)
    #Find degrees
    angles= [math.degrees(angle) for angle in (eulerRot.x, eulerRot.y, eulerRot.z)]
    ##angles= [0,0,0]

    #Find world scale of our object.
    scale= mTransformMtx.scale(api.MSpace.kWorld)

    return [trans.x, trans.y, trans.z], angles, scale

    #If we're in the main namespace run our stuffs!
    # if __name__ == '__main__':
    #     #Defining object name.
    #     nodeName = 'yourName'
    #
    #     #Get Matrix
    #     mat = getMatrix(nodeName)
    #
    #     #Decompose matrix
    #     matDecomp = decompMatrix(nodeName,mat)
    #
    #     #Print our values
    #     # sys.stdout.write('\n---------------------------%s---------------------------\n'%nodeName)
    #     # sys.stdout.write('\nTranslation : %s' %matDecomp[0])
    #     # sys.stdout.write('\nRotation    : %s' %matDecomp[1])
    #     # sys.stdout.write('\nScale       : %s\n' %matDecomp[2])


class point(object):
    def __init__(self, xPoint=None, **kwargs):
        self.setPoint(xPoint, **kwargs)

    @property
    def x(self):
        return self.mPoint.x

    @property
    def y(self):
        return self.mPoint.y

    @property
    def z(self):
        return self.mPoint.z

    @property
    def asMPoint(self):
        return self.mPoint

    @property
    def asMVector(self):
        return OpenMaya.MVector(self.mPoint)

    @property
    def asFPoint(self):
        return self.fPoint

    @property
    def asFVector(self):
        return self.fPoint

    def __add__(self, other):
        return self.addition(other)

    def __sub__(self, other):
        return self.subtract(other)

    def __mul__(self, other):
        if isinstance(other, (point, vector)):
            return self.asMVector * other.asMVector
        elif isinstance(other, (float, int)):
            return vector(self.asMVector * other)
        elif isinstance(other, matrix):
            return vector(self.asMPoint * other.asMatrix)

    def __xor__(self, other):
        ##Cross product
        return point(self.asMVector * other.asMVector)

    def __getitem__(self, key):
        if key in [0, 'x', 'X']:
            return self.x
        elif key in [1, 'y', 'Y']:
            return self.y
        elif key in [2, 'z', 'Z']:
            return self.z
        else:
            return IndexError

    def setPoint(self, xPoint, **kwargs):
        bWorldspace = kwargs.get('bWorldspace', True)

        self.mPoint = OpenMaya.MPoint()
        self.fPoint = [0.0, 0.0, 0.0]

        bSuccess = False

        if isinstance(xPoint, OpenMaya.MPoint):
            self.mPoint = xPoint
            self.fPoint = (xPoint.x, xPoint.y, xPoint.z)
            bSuccess = True

        elif isinstance(xPoint, OpenMaya.MVector):
            self.mPoint = OpenMaya.MPoint(xPoint)
            self.fPoint = (xPoint.x, xPoint.y, xPoint.z)
            bSuccess = True

        ##Tuple of List
        elif isinstance(xPoint, list) or isinstance(xPoint, tuple):
            if len(xPoint) < 3:
                cmds.error("Not a valid mPoint")
            else:
                self.mPoint = OpenMaya.MPoint(xPoint[0], xPoint[1], xPoint[2])
                self.fPoint = (self.mPoint.x, self.mPoint.y, self.mPoint.z)
                bSuccess = True

        ##Maths.point
        elif isinstance(xPoint, point):
            self.mPoint = xPoint.mPoint
            self.fPoint = xPoint.fPoint
            bSuccess = True

        #maths.vector
        elif isinstance(xPoint. vector):
            self.mPoint = OpenMaya.MPoint(xPoint.x, xPoint.y, xPoint.z)
            self.fPoint = xPoint.fPoint
            bSuccess = True

        ##transform
        elif isinstance(xPoint, str):
            if common.toList(xPoint):
                fPos = cmds.xform(xPoint, q=1, ws=bWorldspace, t=1)
                self.mPoint = OpenMaya.MPoint(self.mPoint.x, self.mPoint.y, self.mPoint.z)
                bSuccess = True
            else:
                bSuccess = False

        return bSuccess

class vector(object):

    def __init__(self, xVector=None, **kwargs):

        self.setVector(xVector, **kwargs)

    @property
    def x(self):
        return self.mVector.x

    @property
    def y(self):
        return self.mVector.y

    @property
    def z(self):
        return self.mVector.z

    @property
    def asMVector(self):
        return self.mVector

    @property
    def asMPoint(self):
        return OpenMaya.MPoint(self.mVector)

    @property
    def asFVector(self):
        return self.fVector

    @property
    def asFPoint(self):
        return self.fVector


    def __add__(self, other):
        return vector(self.asMVector + other.asMVector)

    def __sub__(self, other):
        return vector(self.asMVector + other.asMVector)

    def __mul__(self, other):
        if isinstance(other, (point, vector)):
            return self.asMVector * other.asMVector
        elif isinstance(other, (float, int)):
            return vector(self.asMVector * other)
        elif isinstance(other, matrix):
            return vector(self.asMVector * other.asMMatrix)

    def __xor__(self, other):
        return vector(self.asMVector ^ other.asMVector)

    def __getitem__(self, key):
        if key in [0, 'x', 'X']:
            return self.x
        elif key in [1, 'y', 'Y']:
            return self.x
        elif key in [2, 'z', 'Z']:
            return self.z
        else:
            raise IndexError("cVector indices must be 0-2, x,y,z")

    @property
    def length(self):
        return self.asMVector.length()

    def setVector(self, xVector, **kwargs):
        bWorldspace = kwargs.get('bWorldspace', True)

        self.mVector = OpenMaya.MVector()
        self.fVector = (0.0, 0.0, 0.0)

        bSuccess = False

        ##MPint
        if isinstance(xVector, OpenMaya.MPoint) is True:
            self.mVector = OpenMaya.MVector(xVector)
            self.fVector = (xVector.x, xVector.y, xVector.z)
            bSuccess = True

        ##MVector
        elif isinstance(xVector, OpenMaya.MVector) is True:
            self.mVector = xVector
            self.fVector = (self.mVector.x, self.mVector.y, self.mVector.z)
            bSuccess = True

        ##Tuple of list
        elif isinstance(xVector, list) is True or isinstance(xVector, tuple) is True:
            if len(xVector) < 3:
                cmds.warning("Cant set the given vector, the given list or tuple dont at least 3 values")
            else:
                self.mVector = OpenMaya.MVector(xVector[0], xVector[1], xVector[2])
                self.fVector = (self.mVector.x, self.mVector.y, self.mVector.z)
                bSuccess = True

        ##maths.vector
        elif isinstance(xVector, vector) is True:
            self.mVector = xVector.mVector
            self.fVector = xVector.fVector
            bSuccess = True

        ##maths.point()
        elif isinstance(xVector, point) is True:
            self.mVector = OpenMaya.MVector(xVector.x, xVector.y, xVector.z)
            self.fVector = xVector.fPoint
            bSuccess = True

        ##ransform
        elif isinstance(xVector, str) is True:
            if cmds.objExists(xVector):
                fPos = cmds.xform(xVector, q=1, w=bWorldspace, t=1)
                self.mVector = OpenMaya.MVector(fPos[0], fPos[1], fPos[2])
                self.fVector = (self.mVector.x, self.mVector.y, self.MVector.z)
                bSuccess = True

        else:
            cmds.error("Not a known input")


    def normal(self):
        return vector(self.asMVector.normal())

    def normalize(self):
        self.setVector(self.asMVector.normal())

    def dotProduct(self, xVector):
        cVector = vector(xVector)

        fDotProduct = self.asMVector * cVector.asMVector

        return fDotProduct

    def crossProduct(self, xVector):
        cVector = vector(xVector)

        cCrossProduct = vector(self.asMVector ^ cVector.asMVector)

        return cCrossProduct

    def multiply(self, fScaleFactor):
        cResult = vector(self.asMVector * fScaleFactor)

        return cResult

    def multiplyByMatrix(self, xMatrix):
        cMatrix = matrix(xMatrix)

        cResult = vector(self.asMVector * cMatrix.asMMatrix)

        return cResult

    def divide(self, fDivFactor):
        cResult = vector(self.asMVector / fDivFactor)

        return cResult

    def add(self, xVector):
        cVector = vector(xVector)
        cResult = vector(self.asMVector + cVector.asMVector)

        return cResult

    def substract(self, xVector):
        cVector = vector(xVector)

        cResult = vector(self.asMVector - cVector.asMVector)

        return cResult

    def rotateBy(self, xRotation):
        cRotation = rotation(xRotation)
        cResult = vector(self.asMVector.rotateBy(cRotation.asMQuaternion))

        return cResult

    def inverse(self):

        return vector(- self.asMVector)

    def inverseIt(self):
        self.setVector(self.inverse())


class matrix(object):
    def __init__(self, xMatrix=None, **kwargs):
        self.setMatrix(xMatrix, **kwargs)

    @property
    def asMMatrix(self):
        return self.mMatrix

    @property
    def asMTransformationMatrix(self):
        return OpenMaya.MTransformationMatrix(self.mMatrix)

    @property
    def asFMatrix(self):
        return self.fMatrix

    def setMatrix(self, xMatrix, **kwargs):
        bWorldspace = kwargs.get('bWorldspace', True)

        self.mMatrix = OpenMaya.MMatrix()
        self.fMatrix = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0) ##Its 15 but shouldnt it be 16??

        bSuccess = False

        ##Matrix
        if isinstance(xMatrix, OpenMaya.MMatrix) is True:
            self.mMatrix - xMatrix

            m = xMatrix
            self.fMatrix = (
                            m(0,0), m(0,1), m(0,2), m(0,3),
                            m(1,0), m(1,1), m(1,2), m(1,3),
                            m(2,0), m(2,1), m(2,2), m(2,3),
                            m(3,0), m(3,1), m(3,2), m(3,3) )

            bSuccess - True

        ##Tuple of list
        elif isinstance(xMatrix, list) is True or isinstance(xMatrix, tuple) is True:
            if len(xMatrix) < 16:
                cmds.warning("xMatrix is less than 16. Needs 16)")
            else:
                xMatrix = list(xMatrix[0:16])
                OpenMaya.MScriptUtil.createMatrixFromList(xMatrix, self.mMatrix)

                m = self.mMatrix
                self.fMatrix = (
                            m(0,0), m(0,1), m(0,2), m(0,3),
                            m(1,0), m(1,1), m(1,2), m(1,3),
                            m(2,0), m(2,1), m(2,2), m(2,3),
                            m(3,0), m(3,1), m(3,2), m(3,3) )

                bSuccess = True

        elif isinstance(xMatrix, matrix) is True:
            self.mMatrix = xMatrix.mMatrix
            self.fMatrix = xMatrix.fMatrix
            bSuccess = True

        ##transform
        elif isinstance(xMatrix, str) is True:
            if common.toList(xMatrix):
                xMatrix = list(cmds.xform(xMatrix, ws=bWorldspace, q=1, m=1))
                OpenMaya.MScriptUtil.createMatrixFromList(xMatrix, self.mMatrix)

                m = self.mMatrix
                self.fMatrix = (
                                m(0,0), m(0,1), m(0,2), m(0,3),
                                m(1,0), m(1,1), m(1,2), m(1,3),
                                m(2,0), m(2,1), m(2,2), m(2,3),
                                m(3,0), m(3,1), m(3,2), m(3,3) )
                bSuccess = True

        else:
            cmds.warning("Cant set the given matrix. The given value is not a vlid matrix")


class rotation(object):
    def __init__(self, xRotation=None):

        self.setRotation(xRotation)

    @property
    def asMEulerRotation(self):
        return self.mEuler

    @property
    def asEuler(self):
        return self.tEuler

    @property
    def asEulerNoOrder(self):
        return (self.tEuler[0], self.tEuler[1], self.tEuler[2])

    @property
    def asMQuaternion(self):
        return self.mQuat

    @property
    def asQuaternion(self):
        return self.fQuat

    def setRotation(self, xRotation):
        self.mEuler = OpenMaya.MEulerRotation()
        self.tEuler = (0.0, 0.0, 0.0, 'xyz')

        self.mQuat = OpenMaya.MQuaternion
        self.fQuat = (0.0, 0.0, 0.0, 0.0)


        bSuccess = False

        #MEulerRotation
        if isinstance(xRotation, OpenMaya.MEulerRotation) is True:
            self.mEuler = xRotation
            self.tEuler = (
                            OpenMaya.MAngle(self.mEuler.x).asDegrees(),
                            OpenMaya.MAngle(self.mEuler.y).asDegrees(),
                            OpenMaya.MAngle(self.mEuler.z).asDegrees(),
                            self.asOrder(self.mEuler.order))

            self.mQuat = xRotation.asQuaternion()
            self.fQuat = (self.mQuat.x, self.mQuat.y, self.mQuat.z, self.mQuat.w)

            bSuccess = True

        elif isinstance(xRotation, OpenMaya.MQuaternion) is True:
            self.mQuat = xRotation
            self.fQuat = (self.mQuat.x, self.mQuat.y, self.mQuat.z, self.mQuat.w)

            self.mEuler = self.mQuat.asEulerRotation()
            self.tEuler = (
                            OpenMaya.MAngle(self.mEuler.x).asDegrees(),
                            OpenMaya.MAngle(self.mEuler.y).asDegrees(),
                            OpenMaya.MAngle(self.mEuler.z).asDegrees(),
                            self.asOrder(self.mEuler.order))

            bSuccess = True

        ##Tuple of list
        elif isinstance(xRotation, list) is True or isinstance(xRotation, tuple) is True:
            if len(xRotation) < 3:
                cmds.warning("List length is less than 3 not useful for rotation")

            ##Default order euler
            if len(xRotation) == 3:
                self.tEuler = (xRotation[0], xRotation[1], xRotation[2], sDefaultRotOrder)
                self.mEuler = OpenMaya.MEulerRotation(xRotation[0], xRotation[1], xRotation[2], self.asMayaAPIOrder(sDefaultRotOrder))

                self.mQuat = self.mEuler.asQuaternion()
                self.fQuat = (self.mQuat.x, self.mQuat.y, self.mQuat.z, self.mQuat.w)

            elif isinstance(xRotation[3], str):
                self.tEuler = (xRotation[0], xRotation[2], xRotation[2], xRotation[3].lower())
                self.mEuler = OpenMaya.MEulerRotation(xRotation[0], xRotation[1], xRotation[2], self.asMaya.APIOrder(xRotation[3]))

                self.mQuat = self.mEuler.asQuaternion()
                self.fQuat = (self.mQuat.x, self.mQuat.y, self.mQuat.z, self.mQuat.w)

                bSuccess = True

            else:
                self.mQuat = OpenMaya.MQuaternion(xRotation[0], xRotation[1], xRotation[2], xRotation[3])
                self.fQuat = (xRotation[0], xRotation[1], xRotation[2], xRotation[3])

                self.mEuler = self.mQuat.asEulerRotation()
                self.tEuler = (OpenMaya.MAngle(self.mEuler.x).asDegrees(),
                               OpenMaya.MAngle(self.mEuler.y).asDegrees(),
                               OpenMaya.MAngle(self.mEuler.z).asDegrees(),
                               self.asOrder(self.mEuler.order)
                                )

                bSuccess = True

        elif isinstance(xRotation, rotation) is True:
            self.mEuler = xRotation.mEuler
            self.tEuler = xRotation.tEuler

            self.mQuat = xRotation.mQuat
            self.fQuat = xRotation.fQuat

            bSuccess = True

        return bSuccess

    def asMayaAPIOrder(self, xRotOrder):
        if isinstance(xRotOrder, int) is True:
            mMayaAPIOrder = [
                            OpenMaya.MEulerRotation.kXYZ,
                            OpenMaya.MEulerRotation.kYZX,
                            OpenMaya.MEulerRotation.kZXY,
                            OpenMaya.MEulerRotation.kXZY,
                            OpenMaya.MEulerRotation.kYXZ,
                            OpenMaya.MEulerRotation.kZYX,
                            ]

            if len(mMayaAPIOrder) >= xRotOrder:
                return mMayaAPIOrder[xRotOrder]
            else:
                return None

        ##From string
        elif isinstance(xRotOrder, str) is True:
            if xRotOrder.lower() == 'xyz':
                return OpenMaya.MEulerRotation.kXYZ
            elif xRotOrder.lower() == 'yzx':
                return OpenMaya.MEulerRotation.kYZX
            elif xRotOrder.lower() == 'zxy':
                return OpenMaya.MEulerRotation.kZXY
            elif xRotOrder.lower() == 'xzy':
                return OpenMaya.MEulerRotation.kXZY
            elif xRotOrder.lower() == 'yxz':
                return OpenMaya.MEulerRotation.kYXZ
            elif xRotOrder.lower() == 'zxy':
                return OpenMaya.MEulerRotation.kZXY
            else:
                return None

    def asOrder(self, xRotOrder):
        if isinstance(xRotOrder, int) is True:
            sOrder = ['xyz', 'yzx', 'zxy', 'xzy', 'yxz', 'zyx']

            if len(sOrder) >= xRotOrder:
                return sOrder[xRotOrder]
            else:
                None

        elif isinstance(xRotOrder, str) is True:
            if xRotOrder.lower() == 'xyz':
                return 'xyz'
            elif xRotOrder.lower() == 'yzx':
                return 'yzx'
            elif xRotOrder.lower() == 'zxy':
                return 'zxy'
            elif xRotOrder.lower() == 'xzy':
                return 'xzy'
            elif xRotOrder.lower() == 'yxz':
                return 'yxz'
            elif xRotOrder.lower() == 'zxy':
                return 'zxy'
            else:
                return None



























