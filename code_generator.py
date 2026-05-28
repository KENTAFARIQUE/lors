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


class CodeGenerator:
    def __init__(self, ast_root, real_names_map=None, identifiers_map=None):
        self.ast_root = ast_root
        self.real_names = real_names_map or {}
        self.identifiers = identifiers_map or {}
        self.output = []
        self.indent_level = 0


    def emit(self, line):
        self.output.append("  " * self.indent_level + line)

    def generate(self):
        self.output = []
        self.visit(self.ast_root)
        return "\n".join(self.output)

    def visit(self, node):
        if node is None:
            return None

        method = getattr(self, f"visit_{node.type.value}", None)
        if method:
            return method(node)

        for c in node.children:
            self.visit(c)

        return None


    def visit_program(self, node):

        self.declare_vars()

        for c in node.children:
            self.visit(c)

    def declare_vars(self):
        if not self.identifiers:
            return
        names = list(self.identifiers.keys())
        if names:
            self.emit("int " + ", ".join(names) + ";")
            self.emit("")


    def visit_assignment(self, node):
        var = self.visit(node.children[0])
        expr = self.visit(node.children[1]) if len(node.children) > 1 else "0"
        self.emit(f"{var} = {expr};")

    def visit_increment(self, node):
        var = self.visit(node.children[0])
        self.emit(f"{var}++;")

    def visit_decrement(self, node):
        var = self.visit(node.children[0])
        self.emit(f"{var}--;")

    def visit_break(self, node):
        self.emit("break;")

    def visit_continue(self, node):
        self.emit("continue;")


    def visit_while_loop(self, node):
        cond = self.visit(node.children[0])
        body = node.children[1] if len(node.children) > 1 else None

        if cond == "1":
            cond = "true"

        self.emit(f"while ({cond})")
        self.emit("{")

        self.indent_level += 1
        self.visit(body)
        self.indent_level -= 1

        self.emit("}")

    def visit_if_statement(self, node):
        cond = self.visit(node.children[0])
        body = node.children[1] if len(node.children) > 1 else None

        self.emit(f"if ({cond})")
        self.emit("{")

        self.indent_level += 1
        self.visit(body)
        self.indent_level -= 1

        self.emit("}")

    def visit_block(self, node):
        for c in node.children:
            self.visit(c)

    def visit_print(self, node):
        parts = []

        for c in node.children:
            v = self.visit(c)
            if v is not None:
                parts.append(v)

        if not parts:
            self.emit("cout << endl;")
            return

        self.emit("cout << " + " << ".join(parts) + " << endl;")


    def visit_variable(self, node):
        return self.real_names.get(node.value, node.value)

    def visit_number(self, node):
        return str(node.value)

    def visit_string(self, node):
        return f"\"{node.value}\""


    PRECEDENCE = {
        "==": 1, "!=": 1, "<": 1, ">": 1, "<=": 1, ">=": 1,
        "+": 2, "-": 2,
        "*": 3, "/": 3
    }

    def visit_binary_op(self, node):
        left = self.visit(node.children[0])
        right = self.visit(node.children[1])

        op = node.value
        current_prec = self.PRECEDENCE.get(op, 0)

        def wrap(child_node, child_str):
            if child_node.type.value != "binary_op":
                return child_str

            child_op = child_node.value
            child_prec = self.PRECEDENCE.get(child_op, 0)

            if child_prec < current_prec:
                return f"({child_str})"
            return child_str

        left = wrap(node.children[0], left)
        right = wrap(node.children[1], right)

        return f"{left} {op} {right}"


    def generate_to_file(self, path):
        code = self.generate()
        with open(path, "w", encoding="utf-8") as f:
            f.write(code)