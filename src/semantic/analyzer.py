"""
Semantic Analyzer for MinLang Compiler
Phase 3 — Walks the AST and enforces semantic rules:

  1. Every variable must be declared before use.
  2. Variables cannot be re-declared in the same scope.
  3. Types must be compatible in assignments and operations.
  4. Function calls must match the declared signature.
  5. A ``main`` function returning ``int`` is required.
  6. Constants must be initialized and cannot be reassigned.
  7. Return types must match the enclosing function.

The analyzer populates a SymbolTable which is later consumed by the
IR code generator.
"""

from typing import List, Optional
from ..parser.ast_nodes import *
from .symbol_table import SymbolTable, Symbol, SymbolKind, DataType, TypeChecker


# ---------------------------------------------------------------------------
# Custom exception
# ---------------------------------------------------------------------------
class SemanticError(Exception):
    def __init__(self, message: str, line: int = 0, column: int = 0):
        self.message = message
        self.line = line
        self.column = column
        super().__init__(f"Semantic Error at {line}:{column} — {message}")


# ---------------------------------------------------------------------------
# SemanticAnalyzer
# ---------------------------------------------------------------------------
class SemanticAnalyzer:
    """
    Traverses the AST produced by the parser and:
      • builds / validates a SymbolTable
      • checks types of every expression
      • records all errors (non-fatal — keeps going to report many at once)
    """

    def __init__(self):
        self.symbol_table = SymbolTable()
        self.errors: List[SemanticError] = []
        self.current_function_return_type: Optional[DataType] = None
        self.has_main = False

    # -- Error bookkeeping -------------------------------------------------

    def _error(self, msg: str, line: int = 0, col: int = 0):
        self.errors.append(SemanticError(msg, line, col))

    def print_errors(self):
        if not self.errors:
            print("✓ No semantic errors found")
            return
        print(f"\n✗ Found {len(self.errors)} semantic error(s):\n")
        for e in self.errors:
            print(f"  {e}")
        print()

    # -- Entry point -------------------------------------------------------

    def analyze(self, ast: Program) -> bool:
        """Analyze *ast*.  Returns True when there are **no** errors."""
        self.errors.clear()
        self._visit_program(ast)
        if not self.has_main:
            self._error("Program must have a 'main' function")
        return len(self.errors) == 0

    # =====================================================================
    # AST Visitor Methods
    # =====================================================================

    def _visit_program(self, node: Program):
        for decl in node.declarations:
            if isinstance(decl, FunctionDeclaration):
                self._visit_function_decl(decl)
            elif isinstance(decl, VariableDeclaration):
                self._visit_var_decl(decl, is_global=True)

    # --- functions --------------------------------------------------------

    def _visit_function_decl(self, node: FunctionDeclaration):
        # Check main()
        if node.identifier == "main":
            self.has_main = True
            if node.return_type != "int":
                self._error(f"main must return int, got {node.return_type}",
                            node.line, node.column)

        ret_type = DataType.from_string(node.return_type)
        if ret_type == DataType.ERROR:
            self._error(f"Invalid return type: {node.return_type}",
                        node.line, node.column)
            ret_type = DataType.VOID

        # Duplicate check
        if self.symbol_table.lookup_local(node.identifier):
            self._error(f"Function '{node.identifier}' already defined",
                        node.line, node.column)
            return

        # Collect parameter types
        param_types = []
        for p in node.parameters:
            pt = DataType.from_string(p.param_type)
            if pt == DataType.ERROR:
                self._error(f"Invalid param type: {p.param_type}",
                            p.line, p.column)
                pt = DataType.INT
            param_types.append(pt)

        # Register function in (global) scope
        self.symbol_table.define_symbol(
            name=node.identifier, kind=SymbolKind.FUNCTION,
            data_type=ret_type, line=node.line, column=node.column,
            parameters=param_types, return_type=ret_type,
        )

        # Enter function scope
        self.symbol_table.enter_scope()
        self.current_function_return_type = ret_type

        # Define parameters inside the function scope
        for p in node.parameters:
            pt = DataType.from_string(p.param_type)
            if not self.symbol_table.define_symbol(
                name=p.identifier, kind=SymbolKind.PARAMETER,
                data_type=pt, line=p.line, column=p.column,
            ):
                self._error(f"Duplicate parameter '{p.identifier}'",
                            p.line, p.column)
            else:
                self.symbol_table.mark_initialized(p.identifier)

        # Analyze body
        self._visit_block(node.body)

        self.symbol_table.exit_scope()
        self.current_function_return_type = None

    # --- variables --------------------------------------------------------

    def _visit_var_decl(self, node: VariableDeclaration, is_global=False):
        vtype = DataType.from_string(node.var_type)
        if vtype == DataType.ERROR:
            self._error(f"Invalid type: {node.var_type}",
                        node.line, node.column)
            vtype = DataType.INT

        if self.symbol_table.lookup_local(node.identifier):
            self._error(f"'{node.identifier}' already defined in this scope",
                        node.line, node.column)
            return

        kind = SymbolKind.CONSTANT if node.is_const else SymbolKind.VARIABLE
        self.symbol_table.define_symbol(
            name=node.identifier, kind=kind, data_type=vtype,
            line=node.line, column=node.column,
        )

        if node.initializer:
            init_type = self._visit_expression(node.initializer)
            if not TypeChecker.check_assignment(vtype, init_type):
                self._error(f"Cannot assign {init_type.value} to {vtype.value}",
                            node.line, node.column)
            self.symbol_table.mark_initialized(node.identifier)
        elif node.is_const:
            self._error(f"Constant '{node.identifier}' must be initialized",
                        node.line, node.column)

    # --- statements -------------------------------------------------------

    def _visit_block(self, node: Block):
        self.symbol_table.enter_scope()
        for stmt in node.statements:
            self._visit_statement(stmt)
        self.symbol_table.exit_scope()

    def _visit_statement(self, node):
        if isinstance(node, VariableDeclaration):
            self._visit_var_decl(node)
        elif isinstance(node, ExpressionStatement):
            self._visit_expression(node.expression)
        elif isinstance(node, IfStatement):
            self._visit_if(node)
        elif isinstance(node, WhileStatement):
            self._visit_while(node)
        elif isinstance(node, ForStatement):
            self._visit_for(node)
        elif isinstance(node, ReturnStatement):
            self._visit_return(node)
        elif isinstance(node, Block):
            self._visit_block(node)
        elif isinstance(node, PrintStatement):
            self._visit_expression(node.expression)
        elif isinstance(node, ReadStatement):
            self._visit_read(node)

    def _visit_if(self, node: IfStatement):
        ct = self._visit_expression(node.condition)
        if ct != DataType.BOOL:
            self._error(f"If condition must be bool, got {ct.value}",
                        node.line, node.column)
        self._visit_statement(node.then_branch)
        if node.else_branch:
            self._visit_statement(node.else_branch)

    def _visit_while(self, node: WhileStatement):
        ct = self._visit_expression(node.condition)
        if ct != DataType.BOOL:
            self._error(f"While condition must be bool, got {ct.value}",
                        node.line, node.column)
        self._visit_statement(node.body)

    def _visit_for(self, node: ForStatement):
        if node.init:
            if isinstance(node.init, VariableDeclaration):
                self._visit_var_decl(node.init)
            else:
                self._visit_expression(node.init)
        ct = self._visit_expression(node.condition)
        if ct != DataType.BOOL:
            self._error(f"For condition must be bool, got {ct.value}",
                        node.line, node.column)
        if node.increment:
            self._visit_expression(node.increment)
        self._visit_statement(node.body)

    def _visit_return(self, node: ReturnStatement):
        if self.current_function_return_type is None:
            self._error("Return outside of function", node.line, node.column)
            return
        if node.value:
            vt = self._visit_expression(node.value)
            if not TypeChecker.check_assignment(
                    self.current_function_return_type, vt):
                self._error(
                    f"Return type {vt.value} doesn't match "
                    f"function type {self.current_function_return_type.value}",
                    node.line, node.column)
        else:
            if self.current_function_return_type != DataType.VOID:
                self._error(
                    f"Function must return {self.current_function_return_type.value}",
                    node.line, node.column)

    def _visit_read(self, node: ReadStatement):
        sym = self.symbol_table.lookup_symbol(node.identifier)
        if not sym:
            self._error(f"Undefined variable: {node.identifier}",
                        node.line, node.column)
            return
        if sym.kind not in (SymbolKind.VARIABLE, SymbolKind.PARAMETER):
            self._error(f"Cannot read into {sym.kind.value}",
                        node.line, node.column)
        self.symbol_table.mark_initialized(node.identifier)

    # --- expressions (return their DataType) ------------------------------

    def _visit_expression(self, node) -> DataType:
        if isinstance(node, Literal):
            return TypeChecker.get_literal_type(node.literal_type)
        if isinstance(node, Identifier):
            return self._visit_identifier(node)
        if isinstance(node, BinaryExpression):
            return self._visit_binary(node)
        if isinstance(node, UnaryExpression):
            return self._visit_unary(node)
        if isinstance(node, AssignmentExpression):
            return self._visit_assign(node)
        if isinstance(node, CallExpression):
            return self._visit_call(node)
        self._error(f"Unknown expression: {type(node).__name__}")
        return DataType.ERROR

    def _visit_identifier(self, node: Identifier) -> DataType:
        sym = self.symbol_table.lookup_symbol(node.name)
        if not sym:
            self._error(f"Undefined variable: {node.name}",
                        node.line, node.column)
            return DataType.ERROR
        if sym.kind == SymbolKind.VARIABLE and not sym.is_initialized:
            self._error(f"'{node.name}' used before initialization",
                        node.line, node.column)
        return sym.data_type

    def _visit_binary(self, node: BinaryExpression) -> DataType:
        lt = self._visit_expression(node.left)
        rt = self._visit_expression(node.right)
        result = TypeChecker.check_binary_operation(node.operator, lt, rt)
        if result is None:
            self._error(
                f"Invalid operands for '{node.operator}': "
                f"{lt.value} and {rt.value}", node.line, node.column)
            return DataType.ERROR
        return result

    def _visit_unary(self, node: UnaryExpression) -> DataType:
        ot = self._visit_expression(node.operand)
        result = TypeChecker.check_unary_operation(node.operator, ot)
        if result is None:
            self._error(f"Invalid operand for '{node.operator}': {ot.value}",
                        node.line, node.column)
            return DataType.ERROR
        return result

    def _visit_assign(self, node: AssignmentExpression) -> DataType:
        sym = self.symbol_table.lookup_symbol(node.identifier)
        if not sym:
            self._error(f"Undefined variable: {node.identifier}",
                        node.line, node.column)
            return DataType.ERROR
        if sym.kind == SymbolKind.CONSTANT:
            self._error(f"Cannot assign to constant '{node.identifier}'",
                        node.line, node.column)
            return sym.data_type
        if sym.kind == SymbolKind.FUNCTION:
            self._error(f"Cannot assign to function '{node.identifier}'",
                        node.line, node.column)
            return DataType.ERROR
        vt = self._visit_expression(node.value)
        if not TypeChecker.check_assignment(sym.data_type, vt):
            self._error(f"Cannot assign {vt.value} to {sym.data_type.value}",
                        node.line, node.column)
        self.symbol_table.mark_initialized(node.identifier)
        return sym.data_type

    def _visit_call(self, node: CallExpression) -> DataType:
        sym = self.symbol_table.lookup_symbol(node.identifier)
        if not sym:
            self._error(f"Undefined function: {node.identifier}",
                        node.line, node.column)
            return DataType.ERROR
        if sym.kind != SymbolKind.FUNCTION:
            self._error(f"'{node.identifier}' is not a function",
                        node.line, node.column)
            return DataType.ERROR
        # Built-ins have flexible signatures
        if node.identifier in ('read', 'print'):
            for arg in node.arguments:
                self._visit_expression(arg)
            return DataType.VOID
        # Regular function — check argument count & types
        arg_types = [self._visit_expression(a) for a in node.arguments]
        if not TypeChecker.check_function_call(sym.parameters, arg_types):
            expected = ', '.join(p.value for p in sym.parameters)
            got = ', '.join(a.value for a in arg_types)
            self._error(
                f"'{node.identifier}' expects ({expected}), got ({got})",
                node.line, node.column)
        return sym.return_type
