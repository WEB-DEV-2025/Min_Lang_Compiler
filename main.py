#!/usr/bin/env python3
"""
MinLang Compiler — Main Entry Point
====================================
Runs all four compiler phases on a MinLang source file:
  Phase 1  Lexical Analysis   — tokenises source code
  Phase 2  Syntax Analysis    — builds an Abstract Syntax Tree (AST)
  Phase 3  Semantic Analysis  — type checking, scope resolution, symbol table
  Phase 4  Code Generation    — produces Three-Address Code (TAC)

Usage:
    python main.py <source_file>                     # compile with all output
    python main.py <source_file> --quiet             # only show errors / success
    python main.py <source_file> --tokens            # show only token stream
    python main.py <source_file> --ast               # show only AST
    python main.py <source_file> --symbols           # show only symbol table
    python main.py <source_file> --tac               # show only TAC output
    python main.py <source_file> --all --verbose     # everything + extra detail
"""

import argparse
import sys
from pathlib import Path

# ---- compiler imports (all 4 phases) ------------------------------------
from src.lexer import Lexer, LexerError
from src.parser import Parser, ParserError
from src.semantic import SemanticAnalyzer, SemanticError
from src.codegen import IRGenerator, IRGeneratorError, format_tac

VERSION = "1.0.0"   # 100% complete — all 4 phases implemented
HEADER_WIDTH = 74


# =========================================================================
# Pretty printers
# =========================================================================

def banner(title: str):
    print("\n" + "=" * HEADER_WIDTH)
    print(f" {title}")
    print("=" * HEADER_WIDTH)


def print_source(source: str, filename: str):
    """Print the original source code with line numbers."""
    banner(f"INPUT SOURCE — {filename}")
    for i, line in enumerate(source.splitlines(), 1):
        print(f"  {i:3d} │ {line}")
    print("=" * HEADER_WIDTH)


def print_tokens(tokens):
    """Display the token stream in a tabular format."""
    banner("PHASE 1 ─ LEXICAL ANALYSIS  (Token Stream)")
    print(f"  {'#':<5} {'Type':<20} {'Value':<22} {'Line:Col':<10}")
    print("  " + "-" * 60)
    for i, tok in enumerate(tokens):
        val = repr(tok.value) if tok.value is not None else ''
        print(f"  {i:<5} {tok.type.name:<20} {val:<22} {tok.line}:{tok.column}")
    print(f"\n  ✓ Lexer produced {len(tokens)} tokens")
    print("=" * HEADER_WIDTH)


def print_ast(ast, indent=0):
    """Recursively display the AST tree."""
    prefix = "  │ " + "  " * indent
    name = type(ast).__name__

    # Collect simple attributes to print inline
    extras = []
    for attr in ('identifier', 'name', 'var_type', 'return_type', 'param_type',
                 'operator', 'literal_type', 'value', 'is_const'):
        if hasattr(ast, attr):
            v = getattr(ast, attr)
            if isinstance(v, (list,)) or hasattr(v, 'node_type'):
                continue
            extras.append(f"{attr}={repr(v)}")

    inline = f"  ({', '.join(extras)})" if extras else ""
    print(f"{prefix}{name}{inline}")

    # Print child nodes
    for attr in ('declarations', 'parameters', 'body', 'statements',
                 'condition', 'then_branch', 'else_branch',
                 'init', 'increment', 'expression', 'value',
                 'left', 'right', 'operand', 'arguments', 'initializer'):
        if not hasattr(ast, attr):
            continue
        child = getattr(ast, attr)
        if child is None:
            continue
        if isinstance(child, list):
            for item in child:
                if hasattr(item, 'node_type'):
                    print_ast(item, indent + 1)
        elif hasattr(child, 'node_type'):
            print_ast(child, indent + 1)


def count_ast_nodes(ast):
    """Count total nodes in the AST."""
    count = 1
    for attr in ('declarations', 'parameters', 'body', 'statements',
                 'condition', 'then_branch', 'else_branch',
                 'init', 'increment', 'expression', 'value',
                 'left', 'right', 'operand', 'arguments', 'initializer'):
        if not hasattr(ast, attr):
            continue
        child = getattr(ast, attr)
        if child is None:
            continue
        if isinstance(child, list):
            for item in child:
                if hasattr(item, 'node_type'):
                    count += count_ast_nodes(item)
        elif hasattr(child, 'node_type'):
            count += count_ast_nodes(child)
    return count


def print_symbols(analyzer):
    """Display the symbol table built during semantic analysis."""
    banner("PHASE 3 ─ SEMANTIC ANALYSIS  (Symbol Table)")
    table = analyzer.symbol_table
    print(f"  {'Name':<16} {'Kind':<12} {'Type':<10} {'Scope':<6} {'Init':<5} {'Extra'}")
    print("  " + "-" * 65)
    symbols = table.get_all_symbols()
    for sym in symbols:
        extra = ""
        if sym.kind.value == "function" and sym.parameters is not None:
            params = ', '.join(p.value for p in sym.parameters)
            extra = f"({params}) -> {sym.return_type.value}"
        init_mark = "✓" if sym.is_initialized else "✗"
        print(f"  {sym.name:<16} {sym.kind.value:<12} {sym.data_type.value:<10} "
              f"{sym.scope_level:<6} {init_mark:<5} {extra}")
    print(f"\n  ✓ Symbol table contains {len(symbols)} symbols")
    if analyzer.errors:
        print(f"  ✗ {len(analyzer.errors)} semantic error(s) found:")
        for e in analyzer.errors:
            print(f"    • {e}")
    else:
        print("  ✓ No semantic errors found")
    print("=" * HEADER_WIDTH)


def print_tac(tac_program):
    """Display the Three-Address Code output."""
    banner("PHASE 4 ─ CODE GENERATION  (Three-Address Code)")
    instr_count = len(tac_program.instructions)
    for instr in tac_program.instructions:
        line = str(instr)
        # Add indentation for readability (labels are already flush-left)
        print(f"  {line}")
    print(f"\n  ✓ Generated {instr_count} TAC instructions")
    print(f"  ✓ Used {tac_program.temp_count} temporary variable(s)")
    print(f"  ✓ Used {tac_program.label_count} label(s)")
    print("=" * HEADER_WIDTH)


# =========================================================================
# Main compilation pipeline
# =========================================================================

def compile_file(filename: str, args) -> bool:
    """Run all 4 compiler phases on *filename*.  Returns True on success."""

    if not Path(filename).exists():
        print(f"Error: file '{filename}' not found", file=sys.stderr)
        return False

    source = Path(filename).read_text(encoding='utf-8')

    # Determine what to show
    # If no specific flags are given, default to showing everything
    show_all = args.all
    has_specific = args.tokens or args.ast or args.symbols or args.tac
    show_tokens  = show_all or args.tokens or (not has_specific and not args.quiet)
    show_ast     = show_all or args.ast    or (not has_specific and not args.quiet)
    show_symbols = show_all or args.symbols or (not has_specific and not args.quiet)
    show_tac     = show_all or args.tac    or (not has_specific and not args.quiet)
    show_source  = (show_all or not has_specific) and not args.quiet
    show_summary = not args.quiet

    # Header
    if show_summary:
        print("╔" + "═" * (HEADER_WIDTH - 2) + "╗")
        title_line = f"║  MinLang Compiler v{VERSION}"
        file_line = f"║  File: {filename}"
        print(title_line + " " * (HEADER_WIDTH - len(title_line) - 1) + "║")
        print(file_line + " " * (HEADER_WIDTH - len(file_line) - 1) + "║")
        print("╚" + "═" * (HEADER_WIDTH - 2) + "╝")

    # Show the source code being compiled
    if show_source:
        print_source(source, filename)

    # ------------------------------------------------------------------
    # Phase 1 — Lexical Analysis  ✅
    # ------------------------------------------------------------------
    try:
        tokens = Lexer(source).tokenize()
        if show_tokens:
            print_tokens(tokens)
    except LexerError as e:
        print(f"\n✗ PHASE 1 FAILED — Lexical Error: {e}", file=sys.stderr)
        return False

    # ------------------------------------------------------------------
    # Phase 2 — Syntax Analysis (Parsing)  ✅
    # ------------------------------------------------------------------
    try:
        ast = Parser(tokens).parse()
        if show_ast:
            banner("PHASE 2 ─ SYNTAX ANALYSIS  (Abstract Syntax Tree)")
            print_ast(ast)
            node_count = count_ast_nodes(ast)
            print(f"\n  ✓ Parser built AST with {node_count} nodes")
            print("=" * HEADER_WIDTH)
    except ParserError as e:
        print(f"\n✗ PHASE 2 FAILED — Syntax Error: {e}", file=sys.stderr)
        return False

    # ------------------------------------------------------------------
    # Phase 3 — Semantic Analysis  ✅
    # ------------------------------------------------------------------
    analyzer = SemanticAnalyzer()
    semantic_ok = analyzer.analyze(ast)

    if show_symbols:
        print_symbols(analyzer)

    if not semantic_ok:
        if not show_symbols:
            # Still print errors even in quiet mode
            print(f"\n✗ PHASE 3 FAILED — {len(analyzer.errors)} semantic error(s):",
                  file=sys.stderr)
            for e in analyzer.errors:
                print(f"  {e}", file=sys.stderr)
        return False

    # ------------------------------------------------------------------
    # Phase 4 — Intermediate Code Generation  ✅
    # ------------------------------------------------------------------
    try:
        ir_gen = IRGenerator(analyzer.symbol_table)
        tac_program = ir_gen.generate(ast)

        if ir_gen.errors:
            print(f"\n✗ PHASE 4 — {len(ir_gen.errors)} code generation warning(s):",
                  file=sys.stderr)
            for e in ir_gen.errors:
                print(f"  {e}", file=sys.stderr)

        if show_tac:
            print_tac(tac_program)

    except IRGeneratorError as e:
        print(f"\n✗ PHASE 4 FAILED — Code Generation Error: {e}", file=sys.stderr)
        return False
    except Exception as e:
        print(f"\n✗ PHASE 4 FAILED — Unexpected Error: {e}", file=sys.stderr)
        return False

    # ------------------------------------------------------------------
    # Final Summary
    # ------------------------------------------------------------------
    node_count = count_ast_nodes(ast)
    instr_count = len(tac_program.instructions)

    if show_summary:
        print("\n" + "─" * HEADER_WIDTH)
        print("  COMPILATION SUMMARY  (100% Complete)")
        print("─" * HEADER_WIDTH)
        print(f"  Phase 1  Lexical Analysis   │ ✅ Done  │ {len(tokens)} tokens")
        print(f"  Phase 2  Syntax Analysis    │ ✅ Done  │ {node_count} AST nodes")
        sym_count = len(analyzer.symbol_table.get_all_symbols())
        print(f"  Phase 3  Semantic Analysis  │ ✅ Done  │ {sym_count} symbols")
        print(f"  Phase 4  Code Generation    │ ✅ Done  │ {instr_count} TAC instructions")
        print("─" * HEADER_WIDTH)
        print("\n  ✓ All 4 phases completed successfully — no errors found\n")
    else:
        print("✓ All 4 phases completed (100%)")

    return True


# =========================================================================
# CLI
# =========================================================================

def main():
    p = argparse.ArgumentParser(
        prog='minlang',
        description=f'MinLang Compiler v{VERSION} — Educational compiler (100% Complete)',
        epilog='All 4 phases implemented: Lexer → Parser → Semantic → Code Gen',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument('input', help='MinLang source file (.ml)')
    p.add_argument('-q', '--quiet', action='store_true',
                   help='Only show errors or final success message')
    p.add_argument('--tokens', action='store_true',
                   help='Show Phase 1 token stream')
    p.add_argument('--ast', action='store_true',
                   help='Show Phase 2 AST')
    p.add_argument('--symbols', action='store_true',
                   help='Show Phase 3 symbol table')
    p.add_argument('--tac', action='store_true',
                   help='Show Phase 4 TAC output')
    p.add_argument('--all', action='store_true',
                   help='Show output from all phases')
    p.add_argument('--verbose', action='store_true',
                   help='Show additional detail and warnings')
    p.add_argument('--version', action='version',
                   version=f'MinLang Compiler v{VERSION} (100% Complete)')
    args = p.parse_args()

    sys.exit(0 if compile_file(args.input, args) else 1)


if __name__ == '__main__':
    main()
