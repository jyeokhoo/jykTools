#__author__ = 'jyeokhoo'

'''
Small shared helpers used across jykTools.
'''

import maya.cmds as cmds


def toList(sVar):
    '''
    Wraps a single value in a list. Lists, tuples and sets are returned as a list; None returns [].
    '''
    ##List
    
    if isinstance(sVar, list) is True:
        return sVar
    elif isinstance(sVar, tuple) is True or isinstance(sVar, set) is True:
        return list(sVar)
    elif isinstance(sVar, dict) is True:
        return sVar.keys()
    elif sVar is None:
        return None
    else:
        return [sVar]



def getParent(sNode, **kwargs):
    '''
    Returns the parent transform of a node, or None if it has no parent.
    '''
    sParent = cmds.listRelatives(sNode, parent=True, **kwargs)
    # if sParent:
    #     sParent = sParent[0]

    return sParents[0] if sParents else None


def getShapes(sObject, bFullPath=True, noIntermediate=True, meshOnly=False, **kwargs):
    '''
    ##Note intermmeidate shapes are shapes prior to deformation
    Returns the shape nodes under a transform (or the node itself if it is already a shape).
    :param type: optional node type filter, e.g. 'mesh' or 'nurbsCurve'
    '''
    if cmds.listRelatives(sObject, s=1, ni=noIntermediate, fullPath=bFullPath):
        result = cmds.listRelatives(sObject, s=1, ni=noIntermediate, fullPath=bFullPath, **kwargs)
        if meshOnly:
            return [x for x in result if cmds.nodeType(x) == 'mesh']
        return result
    else:
        return None

def getShape(node, intermediate=False):
    """
    From Chad Vernon
    @param[in] node Name of a transform or shape node.
    @param[in] intermediate True to get the intermediate shape, False to get the visible shape.
    @return The name of the desired shape node
    """
    if cmds.nodeType(node) == 'transform':
        shapes = cmds.listRelatives(node, shapes=True, path=True)
        if shapes:
            for shape in shapes:
                isIntermediate = cmds.getAttr('%s.intermediateObject' % shape)
                # Sometimes there are left over intermediate shapes that are not used so
                # check the connections to make sure we get the one that is used.
                if intermediate and isIntermediate and cmds.listConnections(shape, source=False):
                    return shape
                elif not intermediate and not isIntermediate:
                    return shape

            return shapes[0]

    elif cmds.nodeType(node) in ['mesh', 'nurbsCurve', 'nurbsSurface']:
        return node

    return None


