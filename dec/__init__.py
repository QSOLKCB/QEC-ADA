# SPDX-License-Identifier: MPL-2.0
"""Generation IV syndrome-only decoder interfaces."""
from .interface import Code, Result, syndrome, validate_result
from .reference import PreparedDecoder

__all__ = ["Code", "Result", "syndrome", "validate_result", "PreparedDecoder"]
