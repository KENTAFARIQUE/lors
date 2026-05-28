import sys
from lexer import LexicalAnalyzer
from syntax_analyzer import Parser
from semantic_analyzer import SemanticAnalyzer
from code_generator import CodeGenerator


def print_ast_structure(node, level=0):
    indent = "  " * level
    node_info = f"{node.type.value}"
    if node.value:
        node_info += f"={node.value}"
    if node.line:
        node_info += f" (line {node.line})"
    print(f"{indent}{node_info}")
    for child in node.children:
        print_ast_structure(child, level + 1)


def main():
    input_file = "input_code.txt"
    output_file = "output.cpp"
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            input_code = f.read()
    except FileNotFoundError:
        print(f"Error: File {input_file} not found")
        return


    print("\nЛаба 1:")

    lexer = LexicalAnalyzer()
    success = lexer.tokenize(input_code)

    if not success:
        print("Лексический анализ обнаружил ошибки")
        for err in lexer.errors:
            print(f"  {err}")
        return

    print("Lexical analysis completed successfully")
    print(f"  Найдено токенов: {len(lexer.tokens)}")
    print(f"  Идентификаторов: {len(lexer.identifiers)}")

    if lexer.identifiers:
        print("\n  Identifier mapping:")
        for real_name, token_id in lexer.identifiers.items():
            print(f"    {token_id} -> {real_name}")

    lexer.generate_intermediate_xml("intermediate_output.xml")

    parser = Parser(lexer.tokens)
    ast = parser.parse()

    if not ast:
        print("Syntax analysis found errors:")
        for err in parser.errors:
            print(f"  {err}")
        return

    parser.generate_ast_xml("ast_output.xml")

    print("\nAST:")

    print_ast_structure(ast)

    print("\nлаба 3: ")

    semantic_analyzer = SemanticAnalyzer(ast, lexer.real_names)
    is_valid = semantic_analyzer.analyze()

    semantic_analyzer.print_symbol_table()

    if not is_valid:
        print("\nSemantic analysis FAILED - code generation impossible")
        return

    print("\nлаба 4:")

    generator = CodeGenerator(ast, lexer.real_names, lexer.identifiers)
    generator.generate_to_file(output_file)

    print("\nфайл output.cpp создан")


if __name__ == "__main__":
    main()