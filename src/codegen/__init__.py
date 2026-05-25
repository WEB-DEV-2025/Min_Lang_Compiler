"""
Code Generation package for MinLang Compiler
Phase 4: Converts the validated AST into Three-Address Code (TAC).
"""

from .tac import TACOpcode, TACInstruction, TACProgram, format_tac
from .generator import IRGenerator, IRGeneratorError

__all__ = [
    'TACOpcode', 'TACInstruction', 'TACProgram', 'format_tac',
    'IRGenerator', 'IRGeneratorError',
]
