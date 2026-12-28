# src.features.library.services.query
"""
Search query language: text -> tokens -> expression tree -> SQL WHERE clause.

compile_query() is the entry point. Every problem with the query text is
reported as a QueryError.
"""

import math
import re
from dataclasses import dataclass
from enum import Enum, auto

from src.features.library.fields import (
    PLAIN_SEARCH,
    FieldKind,
    SearchField,
    get_search_field,
)

# SQLite refuses expressions nested deeper than 1000 levels
MAX_CONDITIONS = 500
MAX_NESTING = 50


class QueryError(ValueError):
    """A query that cannot be understood.

    Attributes:
        position: Index in the query text where the problem is.
    """

    def __init__(self, message: str, position: int):
        super().__init__(f"{message} (character {position + 1})")
        self.position = position


class TokenType(Enum):
    WORD = auto()
    LPAREN = auto()
    RPAREN = auto()
    COLON = auto()
    OPERATOR = auto()
    AND = auto()
    OR = auto()
    NOT = auto()
    EOF = auto()


@dataclass(frozen=True)
class Token:
    type: TokenType
    value: str
    position: int
    exact: bool = False  # Quoted, so it has to match a whole value


class QueryLexer:
    """Splits a query string into tokens.

    Punctuation inside a word is part of it (AC/DC, P!nk, 3.5). A word directly
    after a colon or an operator is a value: it runs up to the next space or
    parenthesis and is never a keyword (title:and).

    Words made only of punctuation are skipped outside of values, so that
    "The Knife - Heartbeats" finds the song.

    A double quote that is not closed yet makes a normal, non-exact word: results
    keep narrowing down while the user is typing.
    """

    _SPACE = re.compile(r"\s*")
    _OPERATOR = re.compile(r"!=|>=|<=|[<>=]")
    _VALUE = re.compile(r"[^\s()]+")
    _WORD = re.compile(r"(?:[^\s():=<>!]|!(?!=))+")
    _DOUBLE_QUOTED = re.compile(r'"((?:\\"|[^"])*)("?)')
    # The closing quote has to end the word, apostrophes do not
    _SINGLE_QUOTED = re.compile(r"'(.*?)'(?=[\s():=<>!]|$)", re.DOTALL)
    _SYMBOLS = {
        "(": TokenType.LPAREN,
        ")": TokenType.RPAREN,
        ":": TokenType.COLON,
        "!": TokenType.NOT,
    }

    def __init__(self, text: str):
        self.text = text

    def tokenize(self) -> list[Token]:
        """Return all the tokens, ending with an EOF token."""
        tokens: list[Token] = []
        position = 0
        while True:
            start = self._SPACE.match(self.text, position).end()  # type: ignore
            if start == len(self.text):
                tokens.append(Token(TokenType.EOF, "", start))
                return tokens

            previous = tokens[-1].type if tokens and start == position else None
            token, position = self._read_token(start, previous)
            if token is not None:
                tokens.append(token)

    def _read_token(
        self, start: int, previous: TokenType | None
    ) -> tuple[Token | None, int]:
        """Read the token at start.

        Args:
            start: Index of the first character of the token.
            previous: Type of the token directly before, None if a space separates them.
        Returns:
            The token, None if it has to be skipped, and the index after it.
        """
        text = self.text

        if match := self._DOUBLE_QUOTED.match(text, start):
            value = match[1].replace('\\"', '"')
            return Token(TokenType.WORD, value, start, bool(match[2])), match.end()
        if match := self._SINGLE_QUOTED.match(text, start):
            return Token(TokenType.WORD, match[1], start, True), match.end()

        if previous is not TokenType.OPERATOR:
            if match := self._OPERATOR.match(text, start):
                return Token(TokenType.OPERATOR, match[0], start), match.end()

        if previous in (TokenType.COLON, TokenType.OPERATOR):
            if match := self._VALUE.match(text, start):
                return Token(TokenType.WORD, match[0], start), match.end()

        if symbol := self._SYMBOLS.get(text[start]):
            return Token(symbol, text[start], start), start + 1

        match = self._WORD.match(text, start)
        if match is None:
            raise QueryError(f"Unexpected '{text[start]}'", start)
        word = match[0]
        if word.upper() == "AND":
            return Token(TokenType.AND, word, start), match.end()
        if word.upper() == "OR":
            return Token(TokenType.OR, word, start), match.end()
        # Upper case only: "not" is common in titles
        if word == "NOT":
            return Token(TokenType.NOT, word, start), match.end()
        if not any(character.isalnum() for character in word):
            return None, match.end()
        return Token(TokenType.WORD, word, start), match.end()


@dataclass(frozen=True)
class Term:
    """A word to find in any of the main fields."""

    value: str
    exact: bool


@dataclass(frozen=True)
class Comparison:
    """A field compared to a value. Without a value, the field only has to exist."""

    field: str
    operator: str  # One of = < <= > >=
    value: str | None
    exact: bool
    position: int


@dataclass(frozen=True)
class Not:
    operand: Node


@dataclass(frozen=True)
class And:
    operands: list[Node]


@dataclass(frozen=True)
class Or:
    operands: list[Node]


type Node = Term | Comparison | Not | And | Or


class QueryParser:
    """
    A recursive descent parser for search queries.
    Grammar:
    or_expr    : and_expr (OR and_expr)*
    and_expr   : not_expr (AND? not_expr)*  (AND is optional/implicit)
    not_expr   : NOT not_expr | atom
    atom       : LPAREN or_expr RPAREN | comparison | WORD
    comparison : WORD COLON [[OPERATOR] WORD] | WORD OPERATOR WORD
    """

    def __init__(self, tokens: list[Token]):
        self._tokens = tokens
        self._index = 0
        self._nesting = 0
        self._conditions = 0

    @property
    def _current(self) -> Token:
        return self._tokens[self._index]

    def _accept(self, token_type: TokenType) -> Token | None:
        """Consume and return the current token if it has the given type."""
        token = self._current
        if token.type is not token_type:
            return None
        self._index += 1
        return token

    def parse(self) -> Node:
        """Parse the whole query and return its expression tree."""
        node = self._or_expr()
        if self._current.type is not TokenType.EOF:
            raise self._unexpected()
        return node

    def _unexpected(self) -> QueryError:
        token = self._current
        if token.type is TokenType.EOF:
            return QueryError("Search term expected", token.position)
        return QueryError(f"Unexpected '{token.value}'", token.position)

    def _or_expr(self) -> Node:
        operands = [self._and_expr()]
        while self._accept(TokenType.OR):
            operands.append(self._and_expr())
        return operands[0] if len(operands) == 1 else Or(operands)

    def _and_expr(self) -> Node:
        operands = [self._not_expr()]
        while self._current.type not in (
            TokenType.OR,
            TokenType.RPAREN,
            TokenType.EOF,
        ):
            self._accept(TokenType.AND)
            operands.append(self._not_expr())
        return operands[0] if len(operands) == 1 else And(operands)

    def _not_expr(self) -> Node:
        token = self._accept(TokenType.NOT)
        if token is None:
            return self._atom()
        self._enter(token)
        node = Not(self._not_expr())
        self._nesting -= 1
        return node

    def _atom(self) -> Node:
        if opening := self._accept(TokenType.LPAREN):
            self._enter(opening)
            node = self._or_expr()
            if not self._accept(TokenType.RPAREN):
                raise QueryError("Parenthesis is not closed", opening.position)
            self._nesting -= 1
            return node

        word = self._accept(TokenType.WORD)
        if word is None:
            raise self._unexpected()
        self._conditions += 1
        if self._conditions > MAX_CONDITIONS:
            raise QueryError("Query is too long", word.position)

        if self._current.type in (TokenType.COLON, TokenType.OPERATOR):
            return self._comparison(word)
        return Term(word.value, word.exact)

    def _enter(self, token: Token) -> None:
        self._nesting += 1
        if self._nesting > MAX_NESTING:
            raise QueryError("Query is nested too deeply", token.position)

    def _comparison(self, field: Token) -> Node:
        self._accept(TokenType.COLON)
        operator = self._accept(TokenType.OPERATOR)
        value = self._accept(TokenType.WORD)

        if value is None:
            position = self._current.position
            if self._current.type is TokenType.LPAREN:
                raise QueryError("Values with parentheses need quotes", position)
            if operator is not None:
                raise QueryError(f"Value expected after '{operator.value}'", position)
            return Comparison(field.value, "=", None, False, field.position)

        symbol = operator.value if operator else "="
        # != is the opposite of =, so it also finds songs without the field
        negated = symbol == "!="
        node = Comparison(
            field.value,
            "=" if negated else symbol,
            value.value,
            value.exact,
            value.position,
        )
        return Not(node) if negated else node


@dataclass(frozen=True)
class CompiledQuery:
    """A WHERE clause for the songs table and its parameters."""

    where: str
    params: list[str | float]


class SQLGenerator:
    """Converts an expression tree into a SQL WHERE clause.

    Only operators and the expressions of known fields are written into the SQL.
    Anything coming from the query text is passed as a parameter.
    """

    def __init__(self):
        self._params: list[str | float] = []

    def generate(self, node: Node) -> CompiledQuery:
        self._params = []
        where = self._node(node)
        return CompiledQuery(where, self._params)

    def _node(self, node: Node) -> str:
        match node:
            case And(operands):
                return f"({' AND '.join(map(self._node, operands))})"
            case Or(operands):
                return f"({' OR '.join(map(self._node, operands))})"
            case Not(operand):
                return f"NOT {self._node(operand)}"
            case Term(value, exact):
                pattern = self._pattern(value, exact)
                return self._exists(PLAIN_SEARCH, self._LIKE, pattern)
            case Comparison():
                return self._comparison(node)

    _LIKE = r"{} LIKE ? ESCAPE '\'"

    def _comparison(self, node: Comparison) -> str:
        field = get_search_field(node.field)
        if node.value is None:
            return self._exists(field, "{} IS NOT NULL")

        number = _to_number(node.value)
        # Tags of unknown kind are text, unless they are ordered against a number
        if field.kind is FieldKind.NUMBER or (
            field.kind is FieldKind.UNKNOWN
            and node.operator != "="
            and number is not None
        ):
            if number is None:
                raise QueryError(f"'{node.field}' needs a number", node.position)
            return self._exists(field, f"CAST({{}} AS REAL) {node.operator} ?", number)

        if node.operator == "=":
            pattern = self._pattern(node.value, node.exact)
            return self._exists(field, self._LIKE, pattern)
        return self._exists(
            field,
            f"CAST({{}} AS TEXT) {node.operator} ? COLLATE NOCASE",
            node.value,
        )

    def _exists(self, field: SearchField, condition: str, *params: str | float) -> str:
        """SQL that is true if any value of the field meets the condition.

        It is never NULL, which NOT would leave as is.

        Args:
            field: The field to look into.
            condition: SQL condition, with {} in place of the value.
            params: Parameters of the condition.
        """
        if field.expression:
            self._params.extend(params)
            return f"IFNULL({condition.format(field.expression)}, 0)"

        self._params.extend(field.tags)
        self._params.extend(params)
        # MP4 track and disc numbers are stored as [number, total]
        value = (
            "CASE item.type WHEN 'array' THEN json_extract(item.value, '$[0]')"
            " ELSE item.value END"
        )
        # An ID3 frame with several values is stored as one text, with null characters
        # in between. LIKE stops at the first one, so split it into separate items.
        # Backslashes in the text (\\) are rewritten first, they could precede "u0000".
        text = r"replace(tag.value, '\\', '\u005c')"
        items = rf"""json_each(replace({text}, '\u0000', '","'))"""
        return (
            "EXISTS (SELECT 1"
            f" FROM json_each(songs.tags) AS tag, {items} AS item"
            f" WHERE tag.key IN ({', '.join('?' * len(field.tags))})"
            f" AND {condition.format(value)})"
        )

    @staticmethod
    def _pattern(value: str, exact: bool) -> str:
        """LIKE pattern for a whole value (exact) or a part of it."""
        escaped = re.sub(r"([\\%_])", r"\\\1", value)
        return escaped if exact else f"%{escaped}%"


def _to_number(value: str) -> float | None:
    try:
        number = float(value)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def compile_query(text: str) -> CompiledQuery:
    """Compile a search query.

    Raises:
        QueryError: If the query is not valid.
    """
    return SQLGenerator().generate(QueryParser(QueryLexer(text).tokenize()).parse())
