# DEPRECATED: use jyk_triangleIntersection instead.
#
# This module is kept so that older scripts that do
#
#    import TriangleTriangleIntersection as tti
#    tti.mollerIntersect()
#    tti.mollerSelfIntersect()
#
# keep working. Everything now comes from jyk_triangleIntersection, which
# has the Python 3 updates and the intersection fixes.
#
# New code should use:
#
#    import jyk_triangleIntersection as jti
#    jti.mollerIntersect()
#    jti.mollerSelfIntersect()

import warnings

from jyk_triangleIntersection import *  # noqa: F401,F403

warnings.warn(
    'TriangleTriangleIntersection is deprecated, use jyk_triangleIntersection instead.',
    DeprecationWarning,
    stacklevel=2,
)
