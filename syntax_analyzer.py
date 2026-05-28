import xml.etree.ElementTree as ET
import xml.dom.minidom as minidom
from enum import Enum


class NodeType(Enum):
    PROGRAM = "program"
    ASSIGNMENT = "assignment"
    INCREMENT = "increment"
    DECREMENT = "decrement"
    WHILE_LOOP = "while_loop"
    IF_STATEMENT = "if_statement"
    BREAK = "break"
    CONTINUE = "continue"
    PRINT = "print"
    BINARY_OP = "binary_op"
    VARIABLE = "variable"
    NUMBER = "number"
    STRING = "string"
    BLOCK = "block"
    UNARY_OP = "unary_op"


class ASTNode:
    def __init__(self, node_type, value=None, line=0):
        self.type = node_type
        self.value = value
        self.line = line
        self.children = []

    def add_child(self, node):
        if node is not None:
            self.children.append(node)

    def to_xml(self):
        elem = ET.Element(self.type.value)
        if self.value is not None:
            elem.set("value", str(self.value))
        if self.line:
            elem.set("line", str(self.line))

        for c in self.children:
            elem.append(c.to_xml())

        return elem



class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.errors = []


    def cur(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def eat(self, t=None):
        tok = self.cur()
        if not tok:
            return None

        if t and tok[0] != t:
            self.errors.append(f"Line {tok[2]}: expected {t}, got {tok[0]}")
            return None

        self.pos += 1
        return tok

    def match(self, t):
        tok = self.cur()
        return tok and tok[0] == t

    def parse(self):
        self.pos = 0

        self.ast_root = ASTNode(NodeType.PROGRAM)

        while self.cur():
            stmt = self.statement()
            if stmt:
                self.ast_root.add_child(stmt)
            else:
                self.pos += 1

        return self.ast_root


    def statement(self):
        tok = self.cur()
        if not tok:
            return None

        if tok[0] == "KW_WHILE":
            return self.while_stmt()

        if tok[0] == "KW_IF":
            return self.if_stmt()

        if tok[0] == "KW_PRINT":
            return self.print_stmt()

        if tok[0] == "KW_BREAK":
            t = self.eat()
            return ASTNode(NodeType.BREAK, line=t[2])

        if tok[0] == "KW_CONTINUE":
            t = self.eat()
            return ASTNode(NodeType.CONTINUE, line=t[2])

        if tok[0] == "ID":
            return self.assignment_or_expr()

        return None


    def block(self):
        node = ASTNode(NodeType.BLOCK)

        if self.match("INDENT"):
            self.eat("INDENT")

        while self.cur() and not self.match("DEDENT"):
            stmt = self.statement()
            if stmt:
                node.add_child(stmt)
            else:
                self.pos += 1

        if self.match("DEDENT"):
            self.eat("DEDENT")

        return node


    def while_stmt(self):
        t = self.eat("KW_WHILE")

        cond = self.expression(0)

        self.eat("DEL_COLON")
        self.eat("DEL_NEWLINE")

        body = self.block()

        node = ASTNode(NodeType.WHILE_LOOP, line=t[2])
        node.add_child(cond)
        node.add_child(body)
        return node

    def if_stmt(self):
        t = self.eat("KW_IF")

        cond = self.expression(0)

        self.eat("DEL_COLON")
        self.eat("DEL_NEWLINE")

        body = self.block()

        node = ASTNode(NodeType.IF_STATEMENT, line=t[2])
        node.add_child(cond)
        node.add_child(body)
        return node


    def print_stmt(self):
        t = self.eat("KW_PRINT")
        self.eat("DEL_LPAREN")

        node = ASTNode(NodeType.PRINT, line=t[2])

        if not self.match("DEL_RPAREN"):
            node.add_child(self.expression(0))

            while self.match("DEL_COMMA"):
                self.eat()
                node.add_child(self.expression(0))

        self.eat("DEL_RPAREN")
        return node

    def assignment_or_expr(self):
        name = self.eat("ID")
        var = ASTNode(NodeType.VARIABLE, name[1], name[2])

        tok = self.cur()

        if tok and tok[0] == "OP_ASSIGN":
            self.eat()
            expr = self.expression(0)

            node = ASTNode(NodeType.ASSIGNMENT, line=name[2])
            node.add_child(var)
            node.add_child(expr)
            return node

        if tok and tok[0] == "OP_INCR":
            self.eat()
            node = ASTNode(NodeType.INCREMENT, line=name[2])
            node.add_child(var)
            return node

        if tok and tok[0] == "OP_DECR":
            self.eat()
            node = ASTNode(NodeType.DECREMENT, line=name[2])
            node.add_child(var)
            return node

        return var

    PRECEDENCE = {
        "OP_EQ": 1, "OP_NE": 1,
        "OP_LT": 1, "OP_GT": 1,
        "OP_LE": 1, "OP_GE": 1,

        "OP_PLUS": 2, "OP_MINUS": 2,
        "OP_MUL": 3, "OP_DIV": 3,
    }

    def expression(self, min_prec=0):
        left = self.primary()

        while True:
            tok = self.cur()
            if not tok:
                break

            op = tok[0]
            prec = self.PRECEDENCE.get(op, -1)

            if prec < min_prec:
                break

            self.eat()
            right = self.expression(prec + 1)

            node = ASTNode(NodeType.BINARY_OP, tok[1], tok[2])
            node.add_child(left)
            node.add_child(right)

            left = node

        return left

    def primary(self):
        tok = self.cur()

        if not tok:
            return None

        if tok[0] == "ID":
            t = self.eat()
            return ASTNode(NodeType.VARIABLE, t[1], t[2])

        if tok[0] == "CONST_NUM":
            t = self.eat()
            return ASTNode(NodeType.NUMBER, t[1], t[2])

        if tok[0] == "CONST_STR":
            t = self.eat()
            return ASTNode(NodeType.STRING, t[1], t[2])

        if tok[0] == "KW_TRUE":
            t = self.eat()
            return ASTNode(NodeType.NUMBER, "1", t[2])

        if tok[0] == "DEL_LPAREN":
            self.eat()
            expr = self.expression(0)
            self.eat("DEL_RPAREN")
            return expr

        return None

    def generate_ast_xml(self, path):
        if not hasattr(self, "ast_root"):
            self.parse()

        xml = self.ast_root.to_xml()
        raw = ET.tostring(xml, encoding="utf-8")
        pretty = minidom.parseString(raw).toprettyxml(indent="  ")

        with open(path, "w", encoding="utf-8") as f:
            f.write(pretty)