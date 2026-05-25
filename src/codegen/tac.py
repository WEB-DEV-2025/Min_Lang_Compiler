"""
Three-Address Code (TAC) Data Structures for MinLang Compiler

TAC is a popular intermediate representation where every instruction has
at most three operands:   result = arg1 OP arg2

This module defines:
  • TACOpcode  — enum of all possible IR operations
  • TACInstruction — one instruction (opcode + up to 3 operands)
  • TACProgram — a container holding the instruction list, plus helpers
                  for emitting instructions, generating temps, and labels
"""

from dataclasses import dataclass
from typing import List, Optional
from enum import Enum


# ---------------------------------------------------------------------------
# Operation codes
# ---------------------------------------------------------------------------
class TACOpcode(Enum):
    # Arithmetic
    ADD = "add"          # result = arg1 + arg2
    SUB = "sub"          # result = arg1 - arg2
    MUL = "mul"          # result = arg1 * arg2
    DIV = "div"          # result = arg1 / arg2
    MOD = "mod"          # result = arg1 % arg2
    NEG = "neg"          # result = -arg1

    # Relational
    LT  = "lt"           # result = arg1 <  arg2
    GT  = "gt"           # result = arg1 >  arg2
    LE  = "le"           # result = arg1 <= arg2
    GE  = "ge"           # result = arg1 >= arg2
    EQ  = "eq"           # result = arg1 == arg2
    NE  = "ne"           # result = arg1 != arg2

    # Logical
    AND = "and"          # result = arg1 && arg2
    OR  = "or"           # result = arg1 || arg2
    NOT = "not"          # result = !arg1

    # Data movement
    ASSIGN = "assign"    # result = arg1

    # Control flow
    LABEL    = "label"       # result:           (defines a label)
    GOTO     = "goto"        # goto result       (unconditional jump)
    IF_FALSE = "iffalse"     # iffalse arg1 goto result
    IF_TRUE  = "iftrue"      # iftrue  arg1 goto result

    # Functions
    PARAM      = "param"       # param arg1
    CALL       = "call"        # result = call arg1, arg2
    RETURN     = "return"      # return arg1
    RETURN_VOID = "return_void"
    BEGIN_FUNC = "begin_func"  # begin_func result
    END_FUNC   = "end_func"    # end_func result

    # I/O
    READ  = "read"       # read result
    PRINT = "print"      # print arg1

    # Type conversion (for future use)
    INT_TO_FLOAT = "int2float"
    FLOAT_TO_INT = "float2int"


# ---------------------------------------------------------------------------
# Single instruction
# ---------------------------------------------------------------------------
@dataclass
class TACInstruction:
    """
    One TAC instruction.

    Fields:
        opcode: what operation to perform
        result: destination / label  (depending on opcode)
        arg1:   first operand
        arg2:   second operand (optional)
    """
    opcode: TACOpcode
    result: Optional[str] = None
    arg1:   Optional[str] = None
    arg2:   Optional[str] = None

    def __str__(self) -> str:
        op = self.opcode

        if op == TACOpcode.LABEL:
            return f"{self.result}:"
        if op == TACOpcode.GOTO:
            return f"    goto {self.result}"
        if op in (TACOpcode.IF_FALSE, TACOpcode.IF_TRUE):
            word = "iffalse" if op == TACOpcode.IF_FALSE else "iftrue"
            return f"    {word} {self.arg1} goto {self.result}"
        if op == TACOpcode.PARAM:
            return f"    param {self.arg1}"
        if op == TACOpcode.CALL:
            if self.result:
                return f"    {self.result} = call {self.arg1}, {self.arg2}"
            return f"    call {self.arg1}, {self.arg2}"
        if op == TACOpcode.RETURN:
            return f"    return {self.arg1}"
        if op == TACOpcode.RETURN_VOID:
            return f"    return"
        if op == TACOpcode.BEGIN_FUNC:
            return f"\nbegin_func {self.result}"
        if op == TACOpcode.END_FUNC:
            return f"end_func {self.result}\n"
        if op == TACOpcode.READ:
            return f"    read {self.result}"
        if op == TACOpcode.PRINT:
            return f"    print {self.arg1}"
        if op == TACOpcode.ASSIGN:
            return f"    {self.result} = {self.arg1}"
        if op in (TACOpcode.NEG, TACOpcode.NOT):
            sym = '-' if op == TACOpcode.NEG else '!'
            return f"    {self.result} = {sym}{self.arg1}"

        # Binary operation
        _sym = {
            TACOpcode.ADD: '+', TACOpcode.SUB: '-', TACOpcode.MUL: '*',
            TACOpcode.DIV: '/', TACOpcode.MOD: '%',
            TACOpcode.LT: '<', TACOpcode.GT: '>', TACOpcode.LE: '<=',
            TACOpcode.GE: '>=', TACOpcode.EQ: '==', TACOpcode.NE: '!=',
            TACOpcode.AND: '&&', TACOpcode.OR: '||',
        }
        if op in _sym:
            return f"    {self.result} = {self.arg1} {_sym[op]} {self.arg2}"

        return f"    {op.value} {self.result} {self.arg1} {self.arg2}"


# ---------------------------------------------------------------------------
# Program container
# ---------------------------------------------------------------------------
class TACProgram:
    """Holds the entire TAC program and provides emit helpers."""

    def __init__(self):
        self.instructions: List[TACInstruction] = []
        self.temp_count = 0
        self.label_count = 0

    # -- Temp / label generators -------------------------------------------

    def new_temp(self) -> str:
        name = f"t{self.temp_count}"
        self.temp_count += 1
        return name

    def new_label(self, prefix: str = "L") -> str:
        name = f"{prefix}{self.label_count}"
        self.label_count += 1
        return name

    # -- Generic emit ------------------------------------------------------

    def emit(self, opcode, result=None, arg1=None, arg2=None):
        self.instructions.append(TACInstruction(opcode, result, arg1, arg2))

    # -- Convenience emitters ----------------------------------------------

    def emit_label(self, label):
        self.emit(TACOpcode.LABEL, result=label)

    def emit_goto(self, label):
        self.emit(TACOpcode.GOTO, result=label)

    def emit_if_false(self, cond, label):
        self.emit(TACOpcode.IF_FALSE, result=label, arg1=cond)

    def emit_assign(self, dest, src):
        self.emit(TACOpcode.ASSIGN, result=dest, arg1=src)

    def emit_binary_op(self, opcode, result, a1, a2):
        self.emit(opcode, result, a1, a2)

    def emit_unary_op(self, opcode, result, arg):
        self.emit(opcode, result, arg)

    def emit_return(self, value=None):
        if value:
            self.emit(TACOpcode.RETURN, arg1=value)
        else:
            self.emit(TACOpcode.RETURN_VOID)

    def emit_call(self, func, nargs, result=None):
        self.emit(TACOpcode.CALL, result=result, arg1=func, arg2=str(nargs))

    def emit_param(self, val):
        self.emit(TACOpcode.PARAM, arg1=val)

    def emit_read(self, var):
        self.emit(TACOpcode.READ, result=var)

    def emit_print(self, val):
        self.emit(TACOpcode.PRINT, arg1=val)

    def emit_begin_func(self, name):
        self.emit(TACOpcode.BEGIN_FUNC, result=name)

    def emit_end_func(self, name):
        self.emit(TACOpcode.END_FUNC, result=name)

    # -- Output ------------------------------------------------------------

    def __str__(self):
        return '\n'.join(str(i) for i in self.instructions)


def format_tac(program: TACProgram) -> str:
    """Pretty-print a TACProgram for display."""
    lines = ["=== THREE-ADDRESS CODE ===\n"]
    for instr in program.instructions:
        lines.append(str(instr))
    lines.append("\n" + "=" * 30)
    return '\n'.join(lines)
