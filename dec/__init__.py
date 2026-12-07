# SPDX-License-Identifier: MPL-2.0
"""Generation IV syndrome-only decoder interfaces."""
from .interface import Code, Result, syndrome, validate_result, loaded_source
import sys

LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)
from .reference import PreparedDecoder

__all__ = ["Code", "Result", "syndrome", "validate_result", "PreparedDecoder"]
