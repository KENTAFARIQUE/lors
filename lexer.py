import xml.etree.ElementTree as ET


class LexicalAnalyzer:
    def __init__(self):
        self.keywords = {
            'while': 'KW_WHILE',
            'if': 'KW_IF',
            'else': 'KW_ELSE',
            'break': 'KW_BREAK',
            'continue': 'KW_CONTINUE',
            'def': 'KW_DEF',
            'return': 'KW_RETURN',
            'print': 'KW_PRINT',
        }

        self.booleans = {
            'True': 'KW_TRUE',
            'False': 'KW_FALSE',
        }

        self.operators = {
            '+=': 'OP_INCR',
            '-=': 'OP_DECR',
            '==': 'OP_EQ',
            '!=': 'OP_NE',
            '<=': 'OP_LE',
            '>=': 'OP_GE',
            '=': 'OP_ASSIGN',
            '+': 'OP_PLUS',
            '-': 'OP_MINUS',
            '*': 'OP_MUL',
            '/': 'OP_DIV',
            '<': 'OP_LT',
            '>': 'OP_GT',
        }

        self.delimiters = {
            ':': 'DEL_COLON',
            ',': 'DEL_COMMA',
            '(': 'DEL_LPAREN',
            ')': 'DEL_RPAREN',
            '\n': 'DEL_NEWLINE',
        }

        self.tokens = []
        self.errors = []

        self.identifiers = {}
        self.real_names = {}
        self.id_counter = 1

        self.paren_stack = []

    def add_identifier(self, name):
        if name not in self.identifiers:
            tid = f"ID{self.id_counter}"
            self.identifiers[name] = tid
            self.real_names[tid] = name
            self.id_counter += 1
        return self.identifiers[name]

    def error(self, msg):
        self.errors.append(msg)

    def open_paren(self, line):
        self.paren_stack.append(line)

    def close_paren(self, line):
        if not self.paren_stack:
            self.error(f"Line {line}: unexpected ')'")
            return
        self.paren_stack.pop()

    def finalize_parens(self):
        for line in self.paren_stack:
            self.error(f"Line {line}: expected ')' before EOF")

    def tokenize(self, code):
        lines = code.split("\n")

        indent_stack = [0]
        line_num = 1

        for raw_line in lines:

            if not raw_line.strip():
                self.tokens.append(("DEL_NEWLINE", "\\n", line_num))
                line_num += 1
                continue

            indent = len(raw_line) - len(raw_line.lstrip(" "))
            line = raw_line.lstrip(" ")

            if indent > indent_stack[-1]:
                indent_stack.append(indent)
                self.tokens.append(("INDENT", "INDENT", line_num))

            while indent < indent_stack[-1]:
                indent_stack.pop()
                self.tokens.append(("DEDENT", "DEDENT", line_num))

            if "#" in line:
                line = line.split("#")[0]

            pos = 0
            n = len(line)

            while pos < n:
                ch = line[pos]

                if ch.isspace():
                    pos += 1
                    continue

                matched = False
                for op in sorted(self.operators.keys(), key=len, reverse=True):
                    if line.startswith(op, pos):
                        self.tokens.append((self.operators[op], op, line_num))
                        pos += len(op)
                        matched = True
                        break
                if matched:
                    continue

                if ch in self.delimiters:
                    if ch == '(':
                        self.open_paren(line_num)
                    elif ch == ')':
                        self.close_paren(line_num)

                    self.tokens.append((self.delimiters[ch], ch, line_num))
                    pos += 1
                    continue

                if ch.isdigit():
                    num = ""
                    dot = 0

                    while pos < n and (line[pos].isdigit() or line[pos] == "."):
                        if line[pos] == ".":
                            dot += 1
                        num += line[pos]
                        pos += 1

                    if dot > 1:
                        self.error(f"Line {line_num}: invalid number {num}")
                        self.tokens.append(("INVALID_NUMBER", num, line_num))
                    else:
                        self.tokens.append(("CONST_NUM", num, line_num))
                    continue

                if ch in "\"'":
                    quote = ch
                    pos += 1
                    val = ""

                    while pos < n and line[pos] != quote:
                        val += line[pos]
                        pos += 1

                    if pos >= n:
                        self.error(f"Line {line_num}: unterminated string")
                        self.tokens.append(("UNTERMINATED_STRING", val, line_num))
                    else:
                        pos += 1
                        self.tokens.append(("CONST_STR", val, line_num))
                    continue

                if ch.isalpha() or ch == "_":
                    word = ""
                    while pos < n and (line[pos].isalnum() or line[pos] == "_"):
                        word += line[pos]
                        pos += 1

                    if word in self.keywords:
                        self.tokens.append((self.keywords[word], word, line_num))
                    elif word in self.booleans:
                        self.tokens.append((self.booleans[word], word, line_num))
                    else:
                        tid = self.add_identifier(word)
                        self.tokens.append(("ID", tid, line_num))
                    continue

                self.error(f"Line {line_num}: unexpected token '{ch}'")
                self.tokens.append(("UNEXPECTED_TOKEN", ch, line_num))
                pos += 1

            self.tokens.append(("DEL_NEWLINE", "\\n", line_num))
            line_num += 1

        while len(indent_stack) > 1:
            indent_stack.pop()
            self.tokens.append(("DEDENT", "DEDENT", line_num))

        self.finalize_parens()

        return len(self.errors) == 0

    def generate_intermediate_xml(self, output_file):
        root = ET.Element("intermediate_representation")

        id_table = ET.SubElement(root, "identifiers_table")
        for name, tid in self.identifiers.items():
            node = ET.SubElement(id_table, "identifier")
            ET.SubElement(node, "name").text = name
            ET.SubElement(node, "token").text = tid

        tokens_node = ET.SubElement(root, "token_sequence")
        for t in self.tokens:
            node = ET.SubElement(tokens_node, "token")
            ET.SubElement(node, "type").text = t[0]
            ET.SubElement(node, "value").text = str(t[1])
            ET.SubElement(node, "line").text = str(t[2])

        if self.errors:
            err_node = ET.SubElement(root, "errors")
            for e in self.errors:
                ET.SubElement(err_node, "error").text = e

        tree = ET.ElementTree(root)
        try:
            ET.indent(tree, space="  ")
        except:
            pass

        tree.write(output_file, encoding="utf-8", xml_declaration=True)