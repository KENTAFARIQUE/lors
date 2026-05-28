from typing import Dict, List, Optional
from enum import Enum

class SymbolKind(Enum):
    VARIABLE = "variable"

class Symbol:
    def __init__(self, name: str, kind: SymbolKind, line: int):
        self.name = name
        self.kind = kind
        self.line = line

class Scope:
    def __init__(self, name: str = "global", parent: 'Scope' = None):
        self.name = name
        self.parent = parent
        self.symbols: Dict[str, Symbol] = {}
        self.children: List['Scope'] = []
    
    def add_symbol(self, symbol: Symbol) -> bool:
        if symbol.name in self.symbols:
            return False
        self.symbols[symbol.name] = symbol
        return True
    
    def lookup(self, name: str, recursive: bool = True) -> Optional[Symbol]:
        if name in self.symbols:
            return self.symbols[name]
        if recursive and self.parent:
            return self.parent.lookup(name, recursive)
        return None

class SemanticAnalyzer:
    def __init__(self, ast_root, real_names_map):
        self.ast_root = ast_root
        self.real_names = real_names_map
        self.global_scope = Scope("global")
        self.current_scope = self.global_scope
        self.errors = []
        self.loop_depth = 0
        self.builtins = {'print', 'len', 'range', 'str', 'int', 'float'}
    
    def get_real_name(self, token_name):
        if token_name in self.real_names:
            return self.real_names[token_name]
        return token_name
    
    def analyze(self):
        if not self.ast_root:
            self.errors.append("AST is empty")
            return False
        
        print("\nСемантический анализ")
        
        self.visit_node(self.ast_root)
        
        if self.errors:
            print("\nНайдены семантические ошибки:")
            for err in self.errors:
                print(f"  {err}")
            return False
        else:
            print("Семантических ошибок не обнаружено")
        
        return True
    
    def visit_node(self, node):
        if node is None:
            return
        
        method_name = f"visit_{node.type.value}"
        if hasattr(self, method_name):
            getattr(self, method_name)(node)
        else:
            for child in node.children:
                self.visit_node(child)
    
    def visit_program(self, node):
        for child in node.children:
            self.visit_node(child)
    
    def visit_assignment(self, node):
        var_node = node.children[0] if node.children else None
        if var_node and var_node.type.value == "variable":
            var_name = self.get_real_name(var_node.value)
            line = var_node.line
            
            symbol = self.current_scope.lookup(var_name)
            if not symbol:
                new_symbol = Symbol(var_name, SymbolKind.VARIABLE, line)
                self.current_scope.add_symbol(new_symbol)
        
        if len(node.children) > 1:
            self.visit_node(node.children[1])
    
    def visit_increment(self, node):
        var_node = node.children[0] if node.children else None
        if var_node:
            var_name = self.get_real_name(var_node.value)
            line = var_node.line
            
            symbol = self.current_scope.lookup(var_name)
            if not symbol:
                self.errors.append(f"Line {line}: Variable '{var_name}' is not defined")
    
    def visit_decrement(self, node):
        var_node = node.children[0] if node.children else None
        if var_node:
            var_name = self.get_real_name(var_node.value)
            line = var_node.line
            
            symbol = self.current_scope.lookup(var_name)
            if not symbol:
                self.errors.append(f"Line {line}: Variable '{var_name}' is not defined")
    
    def visit_while_loop(self, node):
        self.loop_depth += 1
        print(f"    [DEBUG] Вход в цикл, loop_depth = {self.loop_depth} (строка {node.line})")
        
        new_scope = Scope("while_loop", self.current_scope)
        self.current_scope.children.append(new_scope)
        old_scope = self.current_scope
        self.current_scope = new_scope
        
        if node.children:
            self.visit_node(node.children[0])
        if len(node.children) > 1:
            self.visit_node(node.children[1])
        
        self.current_scope = old_scope
        self.loop_depth -= 1
        print(f"    [DEBUG] Выход из цикла, loop_depth = {self.loop_depth}")
    
    def visit_if_statement(self, node):
        print(f"    [DEBUG] Вход в if, loop_depth = {self.loop_depth} (строка {node.line})")
        
        new_scope = Scope("if_statement", self.current_scope)
        self.current_scope.children.append(new_scope)
        old_scope = self.current_scope
        self.current_scope = new_scope
        
        if node.children:
            self.visit_node(node.children[0])
        if len(node.children) > 1:
            self.visit_node(node.children[1])
        
        self.current_scope = old_scope
        print(f"    [DEBUG] Выход из if, loop_depth = {self.loop_depth}")
    
    def visit_block(self, node):
        for child in node.children:
            self.visit_node(child)
    
    def visit_variable(self, node):
        var_name = self.get_real_name(node.value)
        line = node.line
        
        if var_name not in self.builtins:
            symbol = self.current_scope.lookup(var_name)
            if not symbol:
                self.errors.append(f"Line {line}: Variable '{var_name}' is not defined")
    
    def visit_number(self, node):
        pass
    
    def visit_string(self, node):
        pass
    
    def visit_binary_op(self, node):
        for child in node.children:
            self.visit_node(child)
    
    def visit_print(self, node):
        for child in node.children:
            self.visit_node(child)
    
    def visit_break(self, node):
        print(f"    [DEBUG] Найден break на строке {node.line}, loop_depth = {self.loop_depth}")
        if self.loop_depth == 0:
            self.errors.append(f"Line {node.line}: 'break' outside of loop")
    
    def visit_continue(self, node):
        print(f"    [DEBUG] Найден continue на строке {node.line}, loop_depth = {self.loop_depth}")
        if self.loop_depth == 0:
            self.errors.append(f"Line {node.line}: 'continue' outside of loop")
    
    def print_symbol_table(self, scope=None, level=0):
        if scope is None:
            scope = self.global_scope
        
        indent = "  " * level
        scope_name = "Глобальная" if level == 0 else f"Область: {scope.name}"
        print(f"{indent}[{scope_name}]")
        
        if scope.symbols:
            for name, symbol in scope.symbols.items():
                print(f"{indent}  {name} (строка {symbol.line})")
        else:
            print(f"{indent}  (нет символов)")
        
        for child in scope.children:
            self.print_symbol_table(child, level + 1)