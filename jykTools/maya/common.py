'''
Small shared helpers used across jykTools.
'''

import maya.cmds as cmds


def toList(xValue):
    '''
    Wraps a single value in a list. Lists, tuples and sets are returned as a list; None returns [].
    '''
    if xValue is None:
        return []
    if isinstance(xValue, (list, tuple, set)):
        return list(xValue)
    return [xValue]


def getParent(sNode, bFullPath=False):
    '''
    Returns the parent transform of a node, or None if it has no parent.
    '''
    sParents = cmds.listRelatives(sNode, parent=True, fullPath=bFullPath)
    return sParents[0] if sParents else None


def getShapes(sTransform, type=None, bFullPath=False, bNoIntermediate=True):
    '''
    Returns the shape nodes under a transform (or the node itself if it is already a shape).
    :param type: optional node type filter, e.g. 'mesh' or 'nurbsCurve'
    '''
    dKwargs = {'shapes': True, 'fullPath': bFullPath, 'noIntermediate': bNoIntermediate}
    if type:
        dKwargs['type'] = type

    if cmds.objectType(sTransform, isAType='shape'):
        return [sTransform]

    return cmds.listRelatives(sTransform, **dKwargs) or []
