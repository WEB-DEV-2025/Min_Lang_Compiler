"""
Recursive-Descent Parser for MinLang
====================================
PHASE 2 of the compiler pipeline.

PURPOSE:
  Takes a list of Tokens from the Lexer and organizes them into a 
  tree structure called the Abstract Syntax Tree (AST).
  It ensures the code follows the grammatical rules of the language.

HOW IT WORKS:
  This is a 'Recursive Descent' parser. Each rule in the grammar
  (like 'if statement' or 'binary expression') has its own function.
  The parser starts at the top (Program) and 'descends' into smaller
  rules, calling functions recursively.

OPERATOR PRECEDENCE:
  Handled by having a hierarchy of functions. Lower-level functions
  (like _parse_multiplicative) are called by higher-level ones
  (like _parse_additive). This ensures that * happens before +.
"""

from typing import List, Optional
# Import Token and TokenType from our lexer module
from ..lexer import Token, TokenType
# Import all AST node classes from ast_nodes.py
from .ast_nodes import *


# ---------------------------------------------------------------------------
# Custom exception for parsing errors
# ---------------------------------------------------------------------------
class ParserError(Exception):
    """Raised when the parser encounters tokens that don't match the grammar."""
    def __init__(self, message: str, token: Token):
        self.message = message
        self.token = token
        # Format: line:col - Error message (at 'token_value')
        super().__init__(f"{token.line}:{token.column} — {message} (at '{token.value}')")


# ---------------------------------------------------------------------------
# Parser Class
# ---------------------------------------------------------------------------
class Parser:
    """
    Implements a recursive-descent parser for MinLang.
    
    Attributes:
        tokens:  The full list of tokens from the Lexer.
        current: Index of the next token to be processed.
    """

    def __init__(self, tokens: List[Token]):
        # Store the list of tokens to be parsed
        self.tokens = tokens
        # Pointer to the current token being examined
        self.current = 0

    # ------------------------------------------------------------------
    # Helper methods for navigating the token stream
    # ------------------------------------------------------------------

    def peek(self) -> Token:
        """Look at the current token without consuming it."""
        return self.tokens[self.current]

    def previous(self) -> Token:
        """Get the token we just consumed."""
        return self.tokens[self.current - 1]

    def is_at_end(self) -> bool:
        """Check if we have reached the end of the token stream."""
        return self.peek().type == TokenType.EOF

    def check(self, type: TokenType) -> bool:
        """Check if the current token is of a specific type (doesn't consume)."""
        if self.is_at_end():
            return False
        return self.peek().type == type

    def advance(self) -> Token:
        """Consume the current token and move to the next one."""
        if not self.is_at_end():
            self.current += 1
        return self.previous()

    def match(self, *types: TokenType) -> bool:
        """
        Check if current token matches any of the given types.
        If it matches, it consumes the token and returns True.
        """
        for t in types:
            if self.check(t):
                self.advance() # Move to next token
                return True
        return False

    def consume(self, type: TokenType, message: str) -> Token:
        """
        Expect a specific token type next. 
        If found, consume it. If not, raise a ParserError.
        Example: consume(TokenType.SEMICOLON, "Expected ';' after statement")
        """
        if self.check(type):
            return self.advance()
        raise ParserError(message, self.peek())

    # ------------------------------------------------------------------
    # Parsing Rules (Recursive Descent)
    # ------------------------------------------------------------------

    def parse(self) -> Program:
        """
        Entry point of the parser.
        Grammar: program -> declaration*
        """
        declarations = []
        # While we haven't reached the end, keep parsing top-level declarations
        while not self.is_at_end():
            declarations.append(self._parse_declaration())
        
        # Wrap everything in a root Program node
        return Program(declarations)

    def _parse_declaration(self):
        """
        Decides if we are looking at a variable or a function declaration.
        Grammar: declaration -> func_decl | var_decl
        """
        try:
            # Step 1: Check for optional 'const' keyword modifier
            # Both start with a type (int, float, etc.) or 'const'
            is_const = self.match(TokenType.CONST)
            
            # Step 2: Match the data type (int, float, bool, char, void)
            if self.match(TokenType.INT, TokenType.FLOAT, TokenType.BOOL, TokenType.CHAR, TokenType.VOID):
                var_type = self.previous().value
                # Step 3: Expect the name of the variable or function
                name_token = self.consume(TokenType.IDENTIFIER, "Expected identifier")
                name = name_token.value
                
                # Step 4: Use LOOKAHEAD to determine if this is a function or variable.
                # If the very next token is '(', it MUST be a function declaration.
                if self.check(TokenType.LPAREN):
                    if is_const:
                        # We don't allow 'const int myFunc()', so raise an error here
                        raise ParserError("Functions cannot be declared as const", self.peek())
                    return self._parse_function(var_type, name, name_token)
                
                # If there's no '(', it MUST be a regular variable declaration.
                return self._parse_var_decl(var_type, name, is_const, name_token)
            
            raise ParserError("Expected declaration", self.peek())
        except ParserError as e:
            # Simple error recovery: skip until semicolon to try parsing next decl
            self._synchronize()
            raise e

    def _parse_var_decl(self, var_type: str, name: str, is_const: bool, start_tok: Token):
        """
        Parses: int x = 5;
        """
        initializer = None
        # Check for optional initialization (= value)
        if self.match(TokenType.ASSIGN):
            initializer = self._parse_expression()
        
        # Every variable declaration MUST end with a semicolon
        self.consume(TokenType.SEMICOLON, "Expected ';' after variable declaration")
        return VariableDeclaration(var_type, name, initializer, is_const, start_tok.line, start_tok.column)

    def _parse_function(self, return_type: str, name: str, start_tok: Token):
        """
        Parses: int foo(int a, int b) { ... }
        """
        # Consume the '('
        self.consume(TokenType.LPAREN, "Expected '(' after function name")
        
        parameters = []
        # Parse parameters if the next token isn't ')'
        if not self.check(TokenType.RPAREN):
            while True:
                # Parameter format: type identifier
                self.match(TokenType.INT, TokenType.FLOAT, TokenType.BOOL, TokenType.CHAR)
                p_type = self.previous().value
                p_name = self.consume(TokenType.IDENTIFIER, "Expected parameter name").value
                parameters.append(ParameterDeclaration(p_type, p_name))
                
                # If there's a comma, keep going for more parameters
                if not self.match(TokenType.COMMA):
                    break
        
        # Consume the ')'
        self.consume(TokenType.RPAREN, "Expected ')' after parameters")
        # Parse the function body block { ... }
        body = self._parse_block()
        
        return FunctionDeclaration(return_type, name, parameters, body, start_tok.line, start_tok.column)

    def _parse_statement(self):
        """
        Determines which statement type to parse based on the first token.
        """
        if self.match(TokenType.IF):     return self._parse_if()
        if self.match(TokenType.WHILE):  return self._parse_while()
        if self.match(TokenType.FOR):    return self._parse_for()
        if self.match(TokenType.RETURN): return self._parse_return()
        if self.match(TokenType.PRINT):  return self._parse_print()
        if self.match(TokenType.READ):   return self._parse_read()
        if self.check(TokenType.LBRACE): return self._parse_block()
        
        # Could be a variable declaration starting with a type
        if self.check(TokenType.CONST) or self.peek().type in (TokenType.INT, TokenType.FLOAT, TokenType.BOOL, TokenType.CHAR):
            return self._parse_declaration()
            
        # Default: an expression statement (like x = 5;)
        return self._parse_expression_statement()

    def _parse_block(self):
        """Parses a group of statements inside { ... }"""
        tok = self.consume(TokenType.LBRACE, "Expected '{' to start block")
        statements = []
        # Keep parsing statements until we hit '}'
        while not self.check(TokenType.RBRACE) and not self.is_at_end():
            statements.append(self._parse_statement())
        
        self.consume(TokenType.RBRACE, "Expected '}' after block")
        return Block(statements, tok.line, tok.column)

    def _parse_if(self):
        """Parses: if (condition) { ... } else { ... }"""
        tok = self.previous() # the 'if' token
        self.consume(TokenType.LPAREN, "Expected '(' after 'if'")
        condition = self._parse_expression()
        self.consume(TokenType.RPAREN, "Expected ')' after if condition")
        
        then_branch = self._parse_statement()
        else_branch = None
        # Optional: check for 'else'
        if self.match(TokenType.ELSE):
            else_branch = self._parse_statement()
            
        return IfStatement(condition, then_branch, else_branch, tok.line, tok.column)

    def _parse_while(self):
        """Parses: while (cond) { ... }"""
        tok = self.previous()
        self.consume(TokenType.LPAREN, "Expected '(' after 'while'")
        condition = self._parse_expression()
        self.consume(TokenType.RPAREN, "Expected ')' after condition")
        body = self._parse_statement()
        return WhileStatement(condition, body, tok.line, tok.column)

    def _parse_for(self):
        """Parses: for (init; cond; inc) { ... }
        Init can be a variable declaration (int i = 0) or an expression (i = 0).
        """
        tok = self.previous()
        self.consume(TokenType.LPAREN, "Expected '(' after 'for'")
        
        # Init: can be empty, a variable declaration, or an expression
        init = None
        if not self.match(TokenType.SEMICOLON):
            # Check if it starts with a type keyword → variable declaration
            if self.peek().type in (TokenType.INT, TokenType.FLOAT,
                                    TokenType.BOOL, TokenType.CHAR):
                is_const = self.match(TokenType.CONST)
                self.match(TokenType.INT, TokenType.FLOAT,
                           TokenType.BOOL, TokenType.CHAR)
                var_type = self.previous().value
                name_tok = self.consume(TokenType.IDENTIFIER,
                                        "Expected variable name in for-init")
                init = self._parse_var_decl(var_type, name_tok.value,
                                            is_const, name_tok)
                # _parse_var_decl already consumed the semicolon
            else:
                init = self._parse_expression()
                self.consume(TokenType.SEMICOLON, "Expected ';' after for-init")
            
        # Condition: checked before each loop
        condition = self._parse_expression() if not self.check(TokenType.SEMICOLON) else Literal(True, 'bool')
        self.consume(TokenType.SEMICOLON, "Expected ';' after for-condition")
        
        # Increment: runs after each loop
        increment = self._parse_expression() if not self.check(TokenType.RPAREN) else None
        self.consume(TokenType.RPAREN, "Expected ')' after for-clauses")
        
        body = self._parse_statement()
        return ForStatement(init, condition, increment, body, tok.line, tok.column)

    def _parse_return(self):
        """Parses: return expr;"""
        tok = self.previous()
        value = None
        # If there's no semicolon immediately, parse the return expression
        if not self.check(TokenType.SEMICOLON):
            value = self._parse_expression()
        self.consume(TokenType.SEMICOLON, "Expected ';' after return")
        return ReturnStatement(value, tok.line, tok.column)

    def _parse_print(self):
        """Parses: print(expr);"""
        tok = self.previous()
        self.consume(TokenType.LPAREN, "Expected '(' after 'print'")
        expr = self._parse_expression()
        self.consume(TokenType.RPAREN, "Expected ')' after print value")
        self.consume(TokenType.SEMICOLON, "Expected ';' after print")
        return PrintStatement(expr, tok.line, tok.column)

    def _parse_read(self):
        """Parses: read(variable);"""
        tok = self.previous()
        self.consume(TokenType.LPAREN, "Expected '(' after 'read'")
        name = self.consume(TokenType.IDENTIFIER, "Expected variable name in read()").value
        self.consume(TokenType.RPAREN, "Expected ')' after read variable")
        self.consume(TokenType.SEMICOLON, "Expected ';' after read")
        return ReadStatement(name, tok.line, tok.column)

    def _parse_expression_statement(self):
        """Parses an expression followed by a semicolon (e.g., x = x + 1;)"""
        expr = self._parse_expression()
        self.consume(TokenType.SEMICOLON, "Expected ';' after expression")
        return ExpressionStatement(expr, expr.line, expr.column)

    # ------------------------------------------------------------------
    # Expression Parsing (Hierarchy for Precedence)
    # ------------------------------------------------------------------
    # This section implements "Recursive Descent" to handle operator precedence.
    # The rule is: functions for LOWER precedence operators call functions for 
    # HIGHER precedence operators. 
    # 
    # For example, _parse_additive (+, -) calls _parse_multiplicative (*, /).
    # Because _parse_multiplicative runs first/deeper, the multiplication gets 
    # placed lower in the AST tree, meaning it gets evaluated first!
    # 
    # Lowest precedence (Assignment) -> Highest (Literal/Identifier)

    def _parse_expression(self):
        """
        Entry point for expression parsing. 
        Always starts at the lowest precedence operator (assignment).
        """
        return self._parse_assignment()

    def _parse_assignment(self):
        """
        Handles: x = 5
        Right-associative (x = y = 5)
        """
        expr = self._parse_logical_or() # Try higher precedence first
        
        if self.match(TokenType.ASSIGN):
            # We found an '='
            equals = self.previous()
            value = self._parse_assignment() # Recursively parse right side
            
            # Verify the left side is something we can assign TO (an identifier)
            if isinstance(expr, Identifier):
                return AssignmentExpression(expr.name, value, expr.line, expr.column)
            
            raise ParserError("Invalid assignment target", equals)
            
        return expr

    def _parse_logical_or(self):
        """Handles: a || b"""
        # 1. Parse the left side using the NEXT highest precedence parser (logical AND)
        expr = self._parse_logical_and()
        
        # 2. While the current token is '||', keep building the expression tree
        while self.match(TokenType.OR):
            op = self.previous().value
            
            # 3. Parse the right side using the next highest precedence parser
            right = self._parse_logical_and()
            
            # 4. Combine left and right into a new BinaryExpression node.
            # This makes the tree group correctly from left-to-right.
            expr = BinaryExpression(op, expr, right, expr.line, expr.column)
            
        return expr

    def _parse_logical_and(self):
        """Handles: a && b"""
        expr = self._parse_equality()
        while self.match(TokenType.AND):
            op = self.previous().value
            right = self._parse_equality()
            expr = BinaryExpression(op, expr, right, expr.line, expr.column)
        return expr

    def _parse_equality(self):
        """Handles: == != """
        expr = self._parse_relational()
        while self.match(TokenType.EQUAL, TokenType.NOT_EQUAL):
            op = self.previous().value
            right = self._parse_relational()
            expr = BinaryExpression(op, expr, right, expr.line, expr.column)
        return expr

    def _parse_relational(self):
        """Handles: < > <= >= """
        expr = self._parse_additive()
        while self.match(TokenType.LESS_THAN, TokenType.GREATER_THAN, 
                         TokenType.LESS_EQUAL, TokenType.GREATER_EQUAL):
            op = self.previous().value
            right = self._parse_additive()
            expr = BinaryExpression(op, expr, right, expr.line, expr.column)
        return expr

    def _parse_additive(self):
        """Handles: + - """
        expr = self._parse_multiplicative()
        while self.match(TokenType.PLUS, TokenType.MINUS):
            op = self.previous().value
            right = self._parse_multiplicative()
            expr = BinaryExpression(op, expr, right, expr.line, expr.column)
        return expr

    def _parse_multiplicative(self):
        """Handles: * / % """
        expr = self._parse_unary()
        while self.match(TokenType.MULTIPLY, TokenType.DIVIDE, TokenType.MODULO):
            op = self.previous().value
            right = self._parse_unary()
            expr = BinaryExpression(op, expr, right, expr.line, expr.column)
        return expr

    def _parse_unary(self):
        """Handles: ! - (prefix)"""
        if self.match(TokenType.NOT, TokenType.MINUS):
            op = self.previous().value
            operand = self._parse_unary()
            return UnaryExpression(op, operand, operand.line, operand.column)
        return self._parse_postfix()

    def _parse_postfix(self):
        """Handles: function calls foo(args)"""
        expr = self._parse_primary()
        
        # Check if we are calling this expression (e.g., name followed by '(')
        while self.match(TokenType.LPAREN):
            # It's a function call!
            args = []
            if not self.check(TokenType.RPAREN):
                while True:
                    args.append(self._parse_expression())
                    if not self.match(TokenType.COMMA):
                        break
            self.consume(TokenType.RPAREN, "Expected ')' after arguments")
            
            # Wrap the identifier into a CallExpression
            if isinstance(expr, Identifier):
                expr = CallExpression(expr.name, args, expr.line, expr.column)
            else:
                raise ParserError("Can only call functions", self.previous())
                
        return expr

    def _parse_primary(self):
        """
        The highest precedence — handles the "base units" of expressions:
        literals (numbers, strings), variable names, and grouped ( expressions ).
        """
        # If it's a basic value, just return it as a Literal node
        if self.match(TokenType.INTEGER_LITERAL):
            return Literal(self.previous().value, 'int', self.previous().line, self.previous().column)
        if self.match(TokenType.FLOAT_LITERAL):
            return Literal(self.previous().value, 'float', self.previous().line, self.previous().column)
        if self.match(TokenType.STRING_LITERAL):
            return Literal(self.previous().value, 'string', self.previous().line, self.previous().column)
        if self.match(TokenType.CHAR_LITERAL):
            return Literal(self.previous().value, 'char', self.previous().line, self.previous().column)
        if self.match(TokenType.TRUE, TokenType.FALSE):
            return Literal(self.previous().value, 'bool', self.previous().line, self.previous().column)
            
        if self.match(TokenType.IDENTIFIER):
            return Identifier(self.previous().value, self.previous().line, self.previous().column)
            
        if self.match(TokenType.LPAREN):
            # When we hit a '(', we "restart" the precedence chain from the very bottom.
            # This is how parentheses allow us to override normal math precedence!
            expr = self._parse_expression()
            
            # We must find the closing parenthesis, otherwise it's a syntax error
            self.consume(TokenType.RPAREN, "Expected ')' after expression")
            return expr
            
        raise ParserError("Expected expression", self.peek())

    def _synchronize(self):
        """
        Error recovery: skip tokens until we find a statement boundary (like ';')
        This allows the parser to keep finding more errors instead of stopping at one.
        """
        self.advance()
        while not self.is_at_end():
            if self.previous().type == TokenType.SEMICOLON: return
            
            # Keywords that usually start a new statement
            if self.peek().type in (TokenType.INT, TokenType.FLOAT, TokenType.BOOL,
                                    TokenType.IF, TokenType.WHILE, TokenType.FOR,
                                    TokenType.RETURN, TokenType.PRINT):
                return
            self.advance()
