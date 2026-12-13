'''
Loads Maya plugins by name from MAYA_PLUG_IN_PATH, so no studio-specific paths are hard-coded.
'''

import maya.cmds as cmds


def load(sPluginName):
    '''
    Loads a plugin if it is not already loaded.
    :param sPluginName: plugin name with or without its extension, e.g. 'kdWrap' or 'kdWrap.mll'
    :return: True if the plugin is loaded, False if it could not be found or loaded
    '''
    sName = sPluginName.rsplit('.', 1)[0] if sPluginName.endswith(('.mll', '.so', '.bundle', '.py')) else sPluginName

    if cmds.pluginInfo(sName, query=True, loaded=True):
        return True

    try:
        cmds.loadPlugin(sName, quiet=True)
        return True
    except RuntimeError:
        cmds.warning("Could not load plugin '%s'. Check that it is on MAYA_PLUG_IN_PATH." % sName)
        return False
