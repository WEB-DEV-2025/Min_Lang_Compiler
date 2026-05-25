"""
Lexical Analyzer (Lexer / Scanner) for MinLang Compiler
========================================================
PURPOSE:
  Takes raw source code (a string of characters) and breaks it into
  meaningful chunks called "tokens". This is like how your brain reads
  "int x = 42;" and sees: [keyword:int] [name:x] [equals] [number:42] [semicolon]

HOW IT WORKS (high level):
  1. Start at position 0 of the source string.
  2. Look at the current character.
  3. Based on what it is, delegate to a specialised "reader" function:
       - digit?  → read_number()   → produces INTEGER_LITERAL or FLOAT_LITERAL
       - letter? → read_identifier() → produces IDENTIFIER or a KEYWORD
       - '"'?    → read_string()   → produces STRING_LITERAL
       - '+'?    → read_operator() → produces PLUS
       - etc.
  4. Each reader consumes characters, builds ONE Token, and returns it.
  5. Repeat until we reach the end of the source → emit EOF token.

KEY TECHNIQUE: "Lookahead"
  Sometimes we need to peek at the NEXT character without consuming it.
  Example: When we see '<', is it '<' (less than) or '<=' (less or equal)?
  We use peek() to look one character ahead and decide.
"""

# List is a type hint — List[Token] means "a list of Token objects"
from typing import List, Optional

# Import all the token definitions from tokens.py (same package)
from .tokens import (
    Token,              # The Token dataclass we create instances of
    TokenType,          # The enum of all possible token categories
    KEYWORDS,           # Dict mapping keyword strings → TokenType
    OPERATORS,          # Dict mapping operator strings → TokenType
    DELIMITERS,         # Dict mapping delimiter chars → TokenType
    is_keyword,         # Helper: is this string a keyword?
    get_keyword_type,   # Helper: get the TokenType for a keyword
    is_operator_char,   # Helper: could this char start an operator?
    is_delimiter,       # Helper: is this char a delimiter?
)


# ---------------------------------------------------------------------------
# Custom exception for lexical errors
# ---------------------------------------------------------------------------
# When the lexer encounters something it can't understand (like @, #, etc.),
# it raises this error with a helpful message including the line and column.
class LexerError(Exception):
    """Raised when the lexer encounters an invalid character or sequence."""

    def __init__(self, message: str, line: int, column: int):
        self.message = message       # What went wrong (e.g., "Unexpected character: '@'")
        self.line = line             # Which line of source the error is on
        self.column = column         # Which column on that line
        # Call parent Exception constructor with a formatted string
        super().__init__(f"Lexer Error at {line}:{column} — {message}")


# ---------------------------------------------------------------------------
# Lexer class — the main scanner
# ---------------------------------------------------------------------------
class Lexer:
    """
    Scans MinLang source code character-by-character and produces a token stream.

    How to use:
        lexer = Lexer("int x = 42;")   # Create lexer with source code
        tokens = lexer.tokenize()       # Get list of Token objects

    Attributes:
        source:       The entire source code as one big string.
        position:     Index of the character we are CURRENTLY looking at.
        line:         What line number we are on (starts at 1).
        column:       What column we are on (starts at 1).
        current_char: The character at the current position, or None if past the end.
    """

    def __init__(self, source: str):
        # Store the entire source code string
        self.source = source
        # Start reading from the very first character (index 0)
        self.position = 0
        # We start on line 1, column 1 (human-friendly numbering)
        self.line = 1
        self.column = 1
        # Set current_char to the first character, or None if source is empty
        self.current_char: Optional[str] = source[0] if source else None

    # ------------------------------------------------------------------
    # Core helpers — these are used by ALL the reader functions below
    # ------------------------------------------------------------------

    def error(self, message: str) -> None:
        """Raise a LexerError at the current position.
        Called whenever we encounter something invalid in the source."""
        raise LexerError(message, self.line, self.column)

    def advance(self) -> None:
        """Move forward by one character in the source string.
        Also updates the line and column counters.
        After advancing past the end, current_char becomes None."""
        # If the character we just consumed was a newline, move to next line
        if self.current_char == '\n':
            self.line += 1          # Increment line counter
            self.column = 1         # Reset column to 1 (start of new line)
        else:
            self.column += 1        # Otherwise just move column forward

        # Move position forward by one
        self.position += 1
        # If we've gone past the end of the source, set current_char to None
        if self.position >= len(self.source):
            self.current_char = None
        else:
            # Otherwise update current_char to the new character
            self.current_char = self.source[self.position]

    def peek(self, offset: int = 1) -> Optional[str]:
        """Look ahead at the character 'offset' positions ahead WITHOUT consuming it.
        This is the LOOKAHEAD technique — essential for distinguishing:
          '<' vs '<='    '=' vs '=='    '!' vs '!='    '/' vs '//' vs '/*'
        Returns None if we'd look past the end of source."""
        pos = self.position + offset   # Calculate the position to peek at
        if pos >= len(self.source):    # If that's past the end...
            return None                # ...return None (nothing to see)
        return self.source[pos]        # Otherwise return that character

    # ------------------------------------------------------------------
    # Whitespace and comment skipping
    # ------------------------------------------------------------------

    def skip_whitespace(self) -> None:
        """Skip over spaces, tabs, and carriage returns (NOT newlines).
        Newlines are handled separately because they affect line counting."""
        # Keep advancing as long as current char is a space, tab, or \r
        while self.current_char is not None and self.current_char in ' \t\r':
            self.advance()

    def skip_single_line_comment(self) -> None:
        """Skip from // to the end of the line.
        Called when we detect that current char is '/' and next char is '/'.
        Example: // this is a comment  → everything after // is ignored."""
        # Keep consuming characters until we hit a newline or end of file
        while self.current_char is not None and self.current_char != '\n':
            self.advance()
        # We stop AT the newline — the main loop will handle it

    def skip_multiline_comment(self) -> None:
        """Skip from /* to */.
        Called when we detect '/' followed by '*'.
        Example: /* this can span
                    multiple lines */
        Reports an error if the comment is never closed (unterminated)."""
        self.advance()  # Skip the '/' character
        self.advance()  # Skip the '*' character
        # Now keep reading until we find '*/'
        while self.current_char is not None:
            # Check if current char is '*' and NEXT char is '/'
            if self.current_char == '*' and self.peek() == '/':
                self.advance()  # Skip the '*'
                self.advance()  # Skip the '/'
                return          # Done! Comment is closed.
            self.advance()      # Not */ yet, keep going
        # If we get here, we reached EOF without finding */
        self.error("Unterminated multi-line comment")

    # ------------------------------------------------------------------
    # Token reader functions
    # Each one reads ONE complete token from the source and returns it.
    # ------------------------------------------------------------------

    def read_number(self) -> Token:
        """Read an integer or float literal from the source.
        Called when current_char is a digit (0-9).
        Examples: '42' → Token(INTEGER_LITERAL, 42)
                  '3.14' → Token(FLOAT_LITERAL, 3.14)"""
        # Save the starting position for the token's line:column
        start_line, start_col = self.line, self.column
        num_str = ''           # Build up the number string character by character
        is_float = False       # Track whether we've seen a decimal point

        # Keep consuming characters that are digits or a decimal point
        while self.current_char is not None and (self.current_char.isdigit() or self.current_char == '.'):
            if self.current_char == '.':
                # If we already saw a decimal point, that's an error (e.g., 3.14.5)
                if is_float:
                    self.error("Multiple decimal points in number")
                is_float = True          # Mark that this is a float
                num_str += '.'           # Add the '.' to our string
                self.advance()           # Move past the '.'
                # After a decimal point, there MUST be a digit (3. alone is invalid)
                if self.current_char is None or not self.current_char.isdigit():
                    self.error("Expected digit after decimal point")
            else:
                # Regular digit — just add it and advance
                num_str += self.current_char
                self.advance()

        # Now create and return the appropriate token
        if is_float:
            # Convert "3.14" string → 3.14 float value
            return Token(TokenType.FLOAT_LITERAL, float(num_str), start_line, start_col)
        # Convert "42" string → 42 integer value
        return Token(TokenType.INTEGER_LITERAL, int(num_str), start_line, start_col)

    def read_identifier(self) -> Token:
        """Read an identifier or keyword from the source.
        Called when current_char is a letter or underscore.
        First collects all alphanumeric chars, then checks if it's a keyword.
        Examples: 'while' → Token(WHILE, 'while')  (it's a keyword!)
                  'myVar' → Token(IDENTIFIER, 'myVar')  (not a keyword, so it's a name)
                  'true'  → Token(TRUE, True)  (keyword with boolean value)"""
        start_line, start_col = self.line, self.column
        text = ''  # Build up the identifier string

        # Keep consuming letters, digits, and underscores
        # (identifiers can contain digits and _, but must START with a letter)
        while self.current_char is not None and (self.current_char.isalnum() or self.current_char == '_'):
            text += self.current_char   # Add character to our identifier string
            self.advance()              # Move to next character

        # Now check: is this collected text a KEYWORD or a regular IDENTIFIER?
        if is_keyword(text):
            # It's a keyword! Get its TokenType from the KEYWORDS dict
            tt = get_keyword_type(text)
            # Special case: 'true' and 'false' store actual Python booleans
            if tt == TokenType.TRUE:
                return Token(tt, True, start_line, start_col)   # value = True (Python bool)
            if tt == TokenType.FALSE:
                return Token(tt, False, start_line, start_col)  # value = False (Python bool)
            # All other keywords store their text as the value
            return Token(tt, text, start_line, start_col)

        # Not a keyword → it's a user-defined identifier (variable/function name)
        return Token(TokenType.IDENTIFIER, text, start_line, start_col)

    def read_string(self) -> Token:
        """Read a double-quoted string literal, handling escape sequences.
        Called when current_char is '"'.
        Example: "hello\nworld" → Token(STRING_LITERAL, 'hello\\nworld')
        Escape sequences: \\n (newline), \\t (tab), \\\\ (backslash), etc."""
        start_line, start_col = self.line, self.column
        self.advance()  # Skip the opening " (we don't want it in the value)
        value = ''      # Build up the string contents

        # Keep reading until we find the closing " or reach end of file
        while self.current_char is not None and self.current_char != '"':
            if self.current_char == '\\':
                # Backslash means an ESCAPE SEQUENCE — the next char has special meaning
                self.advance()  # Move past the backslash
                # Map of escape characters → what they actually represent
                esc = {'n': '\n', 't': '\t', 'r': '\r', '\\': '\\', '"': '"', '0': '\0'}
                # Check if the character after \ is a valid escape
                if self.current_char is None or self.current_char not in esc:
                    self.error(f"Invalid escape sequence: \\{self.current_char}")
                value += esc[self.current_char]  # Add the actual character (not the \n literal)
                self.advance()  # Move past the escape character
            elif self.current_char == '\n':
                # A raw newline inside a string is not allowed
                self.error("Unterminated string literal (newline inside string)")
            else:
                # Regular character — just add it to the value
                value += self.current_char
                self.advance()

        # If current_char is None, we hit EOF without finding the closing "
        if self.current_char is None:
            self.error("Unterminated string literal")
        self.advance()  # Skip the closing " (we don't want it in the value either)
        return Token(TokenType.STRING_LITERAL, value, start_line, start_col)

    def read_char(self) -> Token:
        """Read a single-quoted character literal.
        Called when current_char is a single quote ('). 
        MinLang char literals hold exactly ONE character.
        Example: 'a' → Token(CHAR_LITERAL, 'a')
                 '\\n' → Token(CHAR_LITERAL, newline character)"""
        start_line, start_col = self.line, self.column
        self.advance()  # Skip the opening ' quote

        # Check for empty char literal like ''
        if self.current_char is None or self.current_char == "'":
            self.error("Empty character literal")

        if self.current_char == '\\':
            # Escape sequence inside char literal (e.g., '\n')
            self.advance()  # Move past the backslash
            esc = {'n': '\n', 't': '\t', 'r': '\r', '\\': '\\', "'": "'", '0': '\0'}
            if self.current_char is None or self.current_char not in esc:
                self.error(f"Invalid escape sequence: \\{self.current_char}")
            char_val = esc[self.current_char]  # Get the actual character
            self.advance()                     # Move past the escape char
        else:
            # Regular single character
            char_val = self.current_char   # Store the character
            self.advance()                 # Move past it

        # After exactly one character, we MUST see the closing '
        if self.current_char != "'":
            self.error("Character literal must be exactly one character")
        self.advance()  # Skip the closing ' quote
        return Token(TokenType.CHAR_LITERAL, char_val, start_line, start_col)

    def read_operator(self) -> Token:
        """Read a one-character or two-character operator.
        Called when current_char could start an operator (+, -, <, =, !, etc.).

        KEY INSIGHT: We try the TWO-character match FIRST.
        Why? Because '<=' must be recognized as ONE token (LESS_EQUAL),
        not as two separate tokens '<' and '='.
        
        Example: '<=' → Token(LESS_EQUAL, '<=')   (matched as 2-char operator)
                 '<'  → Token(LESS_THAN, '<')       (no second char, so 1-char)
                 '+'  → Token(PLUS, '+')             (always 1-char)"""
        start_line, start_col = self.line, self.column

        # STEP 1: Try two-character match first (peek ahead)
        if self.peek() is not None:
            # Concatenate current char + next char to form a 2-char string
            two = self.current_char + self.peek()
            # Check if this 2-char combo is in the OPERATORS dict
            if two in OPERATORS:
                self.advance()  # Consume first character
                self.advance()  # Consume second character
                return Token(OPERATORS[two], two, start_line, start_col)

        # STEP 2: No 2-char match → try single-character operator
        ch = self.current_char
        if ch in OPERATORS:
            self.advance()  # Consume the single character
            return Token(OPERATORS[ch], ch, start_line, start_col)

        # If we get here, the character looked like it could be an operator
        # but isn't one we recognize
        self.error(f"Unknown operator: {ch}")

    # ------------------------------------------------------------------
    # Main scanning loop — this is the heart of the lexer
    # ------------------------------------------------------------------

    def get_next_token(self) -> Token:
        """Get the next token from the source.
        This is the main dispatch method. It looks at current_char and
        decides which reader to call. Called repeatedly by tokenize().
        Returns an EOF token when the source is exhausted."""

        # Keep looping until we produce a token or reach EOF
        while self.current_char is not None:

            # --- Skip whitespace (spaces, tabs, carriage returns) ---
            if self.current_char in ' \t\r':
                self.skip_whitespace()
                continue  # Go back to top of loop and check what's next

            # --- Skip newlines (but advance() updates the line counter) ---
            if self.current_char == '\n':
                self.advance()
                continue

            # --- Detect single-line comment: // ---
            # We check BOTH chars: current is '/' AND next is '/'
            if self.current_char == '/' and self.peek() == '/':
                self.skip_single_line_comment()
                continue

            # --- Detect multi-line comment: /* ... */ ---
            # We check BOTH chars: current is '/' AND next is '*'
            if self.current_char == '/' and self.peek() == '*':
                self.skip_multiline_comment()
                continue

            # --- Number literal (starts with a digit) ---
            if self.current_char.isdigit():
                return self.read_number()

            # --- Identifier or keyword (starts with letter or _) ---
            if self.current_char.isalpha() or self.current_char == '_':
                return self.read_identifier()

            # --- String literal (starts with double quote) ---
            if self.current_char == '"':
                return self.read_string()

            # --- Character literal (starts with single quote) ---
            if self.current_char == "'":
                return self.read_char()

            # --- Operator (starts with +, -, *, <, =, !, etc.) ---
            if is_operator_char(self.current_char):
                return self.read_operator()

            # --- Delimiter (;, ,, (, ), {, }, [, ]) ---
            if is_delimiter(self.current_char):
                ch = self.current_char           # Save the character
                line, col = self.line, self.column  # Save position
                self.advance()                   # Consume it
                return Token(DELIMITERS[ch], ch, line, col)

            # --- None of the above? Unknown character → error ---
            # Characters like @, #, $, etc. are not valid in MinLang
            self.error(f"Unexpected character: '{self.current_char}'")

        # We've reached the end of the source string
        # Return a special EOF token to signal "no more tokens"
        return Token(TokenType.EOF, None, self.line, self.column)

    def tokenize(self) -> List[Token]:
        """Tokenize the ENTIRE source code and return a list of tokens.
        The list always ends with an EOF token.
        This is the method you call from outside: Lexer(source).tokenize()"""
        tokens: List[Token] = []    # Start with an empty list
        while True:
            tok = self.get_next_token()  # Get the next token
            tokens.append(tok)           # Add it to our list
            if tok.type == TokenType.EOF:  # If it's EOF, we're done
                break
        return tokens  # Return the complete list of tokens
