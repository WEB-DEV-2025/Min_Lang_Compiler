"""
IR Generator for MinLang Compiler
Phase 4 — Walks the validated AST and emits Three-Address Code (TAC).

The generator does NOT perform any type checking (that was done in Phase 3).
It focuses purely on translating AST constructs into a flat list of TAC
instructions that a hypothetical back-end could convert to assembly.

Key design decisions:
  • Temporary variables (t0, t1, …) hold intermediate expression results.
  • Labels (L0, L1, …) are generated for control-flow targets.
  • Function calls push parameters in reverse order (stack convention).
  • Built-in ``print`` and ``read`` are emitted as special I/O instructions.
"""

from typing import Optional, List
from ..parser.ast_nodes import *
from ..semantic import DataType, SymbolTable
from .tac import TACProgram, TACOpcode


# ---------------------------------------------------------------------------
# Custom exception
# ---------------------------------------------------------------------------
class IRGeneratorError(Exception):
    def __init__(self, message: str, line: int = 0, column: int = 0):
        self.message = message
        self.line = line
        self.column = column
        super().__init__(f"IR Error at {line}:{column} — {message}")


# ---------------------------------------------------------------------------
# IRGenerator
# ---------------------------------------------------------------------------
class IRGenerator:
    """
    Translates a MinLang AST into Three-Address Code.

    Usage:
        gen = IRGenerator(symbol_table)
        tac = gen.generate(ast)       # returns TACProgram
    """

    def __init__(self, symbol_table: SymbolTable):
        self.program = TACProgram()
        self.symbol_table = symbol_table
        self.current_function: Optional[str] = None
        self.errors: List[IRGeneratorError] = []

    def _error(self, msg, line=0, col=0):
        self.errors.append(IRGeneratorError(msg, line, col))

    # -- Entry point -------------------------------------------------------

    def generate(self, ast: Program) -> TACProgram:
        self.errors.clear()
        for decl in ast.declarations:
            if isinstance(decl, FunctionDeclaration):
                self._gen_function(decl)
            elif isinstance(decl, VariableDeclaration):
                self._gen_global_var(decl)
        return self.program

    # -- Top-level ---------------------------------------------------------

    def _gen_global_var(self, node: VariableDeclaration):
        if node.initializer:
            val = self._gen_expr(node.initializer)
            self.program.emit_assign(node.identifier, val)

    def _gen_function(self, node: FunctionDeclaration):
        self.current_function = node.identifier
        self.program.emit_begin_func(node.identifier)
        self._gen_stmt(node.body)
        if node.return_type == "void":
            self.program.emit_return()
        self.program.emit_end_func(node.identifier)
        self.current_function = None

    # -- Statements --------------------------------------------------------

    def _gen_stmt(self, node):
        if isinstance(node, Block):
            for s in node.statements:
                self._gen_stmt(s)
        elif isinstance(node, VariableDeclaration):
            if node.initializer:
                val = self._gen_expr(node.initializer)
                self.program.emit_assign(node.identifier, val)
        elif isinstance(node, ExpressionStatement):
            self._gen_expr(node.expression)
        elif isinstance(node, IfStatement):
            self._gen_if(node)
        elif isinstance(node, WhileStatement):
            self._gen_while(node)
        elif isinstance(node, ForStatement):
            self._gen_for(node)
        elif isinstance(node, ReturnStatement):
            self._gen_return(node)
        elif isinstance(node, PrintStatement):
            val = self._gen_expr(node.expression)
            self.program.emit_print(val)
        elif isinstance(node, ReadStatement):
            self.program.emit_read(node.identifier)

    def _gen_if(self, node: IfStatement):
        cond = self._gen_expr(node.condition)
        else_label = self.program.new_label("else")
        end_label  = self.program.new_label("endif")

        if node.else_branch:
            self.program.emit_if_false(cond, else_label)
            self._gen_stmt(node.then_branch)
            self.program.emit_goto(end_label)
            self.program.emit_label(else_label)
            self._gen_stmt(node.else_branch)
            self.program.emit_label(end_label)
        else:
            self.program.emit_if_false(cond, end_label)
            self._gen_stmt(node.then_branch)
            self.program.emit_label(end_label)

    def _gen_while(self, node: WhileStatement):
        start = self.program.new_label("while_start")
        end   = self.program.new_label("while_end")
        self.program.emit_label(start)
        cond = self._gen_expr(node.condition)
        self.program.emit_if_false(cond, end)
        self._gen_stmt(node.body)
        self.program.emit_goto(start)
        self.program.emit_label(end)

    def _gen_for(self, node: ForStatement):
        if node.init:
            if isinstance(node.init, VariableDeclaration):
                self._gen_stmt(node.init)
            else:
                self._gen_expr(node.init)
        start = self.program.new_label("for_start")
        end   = self.program.new_label("for_end")
        self.program.emit_label(start)
        cond = self._gen_expr(node.condition)
        self.program.emit_if_false(cond, end)
        self._gen_stmt(node.body)
        if node.increment:
            self._gen_expr(node.increment)
        self.program.emit_goto(start)
        self.program.emit_label(end)

    def _gen_return(self, node: ReturnStatement):
        if node.value:
            val = self._gen_expr(node.value)
            self.program.emit_return(val)
        else:
            self.program.emit_return()

    # -- Expressions (return the name of the variable holding the result) --

    def _gen_expr(self, node) -> str:
        if isinstance(node, Literal):
            return self._gen_literal(node)
        if isinstance(node, Identifier):
            return node.name
        if isinstance(node, BinaryExpression):
            return self._gen_binary(node)
        if isinstance(node, UnaryExpression):
            return self._gen_unary(node)
        if isinstance(node, AssignmentExpression):
            return self._gen_assign(node)
        if isinstance(node, CallExpression):
            return self._gen_call(node)
        self._error(f"Unknown expression: {type(node).__name__}")
        return self.program.new_temp()

    def _gen_literal(self, node: Literal) -> str:
        v = node.value
        if isinstance(v, bool):
            return "1" if v else "0"
        if isinstance(v, str):
            return f'"{v}"'
        return str(v)

    def _gen_binary(self, node: BinaryExpression) -> str:
        left  = self._gen_expr(node.left)
        right = self._gen_expr(node.right)
        result = self.program.new_temp()
        _map = {
            '+': TACOpcode.ADD, '-': TACOpcode.SUB, '*': TACOpcode.MUL,
            '/': TACOpcode.DIV, '%': TACOpcode.MOD,
            '<': TACOpcode.LT,  '>': TACOpcode.GT,
            '<=': TACOpcode.LE, '>=': TACOpcode.GE,
            '==': TACOpcode.EQ, '!=': TACOpcode.NE,
            '&&': TACOpcode.AND, '||': TACOpcode.OR,
        }
        op = _map.get(node.operator)
        if op:
            self.program.emit_binary_op(op, result, left, right)
        else:
            self._error(f"Unknown operator: {node.operator}",
                        node.line, node.column)
        return result

    def _gen_unary(self, node: UnaryExpression) -> str:
        operand = self._gen_expr(node.operand)
        result = self.program.new_temp()
        _map = {'-': TACOpcode.NEG, '!': TACOpcode.NOT}
        op = _map.get(node.operator)
        if op:
            self.program.emit_unary_op(op, result, operand)
        else:
            self._error(f"Unknown unary op: {node.operator}",
                        node.line, node.column)
        return result

    def _gen_assign(self, node: AssignmentExpression) -> str:
        val = self._gen_expr(node.value)
        self.program.emit_assign(node.identifier, val)
        return node.identifier

    def _gen_call(self, node: CallExpression) -> str:
        # Built-in I/O
        if node.identifier == "print" and node.arguments:
            val = self._gen_expr(node.arguments[0])
            self.program.emit_print(val)
            return ""
        if node.identifier == "read" and node.arguments:
            val = self._gen_expr(node.arguments[0])
            self.program.emit_read(val)
            return ""

        # Regular call — push params in reverse
        for arg in reversed(node.arguments):
            self.program.emit_param(self._gen_expr(arg))

        sym = self.symbol_table.lookup_symbol(node.identifier)
        if sym and sym.return_type != DataType.VOID:
            result = self.program.new_temp()
            self.program.emit_call(node.identifier, len(node.arguments), result)
            return result
        else:
            self.program.emit_call(node.identifier, len(node.arguments))
            return ""
