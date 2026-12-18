__author__ = 'Jeremy'

import os
import maya.cmds as cmds

# cmds.loadPlugin('%s/uClosestPoints.mll' % mainPath)
# cmds.loadPlugin('%s/uSkinWeights.py' % mainPath)
##cppPath = 'H:/pipeline/'
##pyPath = 'H:/pipeline/'


def load(sPluginName, path=None):
    '''
    Loads a plugin if it is not already loaded.
    :param sPluginName: plugin name with or without its extension, e.g. 'kdWrap' or 'kdWrap.mll'
    :return: True if the plugin is loaded, False if it could not be found or loaded
    '''
    print("Loading maya plugin: %s" % pluginName)
    if not path:
        if '.mll' in pluginName:
            path = cppPath
        elif '.py' in pluginName:
            path = pyPath

    sName = sPluginName.rsplit('.', 1)[0] if sPluginName.endswith(('.mll', '.so', '.bundle', '.py')) else sPluginName

    if cmds.pluginInfo(sName, query=True, loaded=True):
        return True

    try:
        cmds.loadPlugin(sName, quiet=True)
        return True
    except RuntimeError:
        cmds.warning("Could not load plugin '%s'. Check that it is on MAYA_PLUG_IN_PATH." % sName)
        return False