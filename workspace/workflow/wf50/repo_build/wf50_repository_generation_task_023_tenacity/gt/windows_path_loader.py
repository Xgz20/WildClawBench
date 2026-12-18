"""Execute trusted original Python with audited filesystem-prefix transport only."""
import ast
import importlib.abc
import importlib.machinery
import importlib.util
from pathlib import Path
import hashlib
import sys


class Loader:
    def __init__(self, trusted, mapping):
        self.trusted = Path(trusted).resolve()
        self.mapping = mapping
        self.receipts = []

    def code(self, path):
        path = Path(path).resolve()
        raw = path.read_bytes()
        tree = ast.parse(raw, filename=str(path))
        replacements = []
        mapping = self.mapping
        class Transport(ast.NodeTransformer):
            def visit_Constant(self, node):
                if isinstance(node.value, str):
                    for old, new in mapping.items():
                        if node.value == old or node.value.startswith(old+'/'):
                            replacement = new+node.value[len(old):]
                            replacements.append({'line': node.lineno, 'original': node.value, 'mapped': replacement})
                            return ast.copy_location(ast.Constant(replacement), node)
                return node
        tree = Transport().visit(tree)
        ast.fix_missing_locations(tree)
        self.receipts.append({'source': str(path), 'sha256': hashlib.sha256(raw).hexdigest(),
                              'path_replacements': replacements})
        return compile(tree, str(path), 'exec')

    def execute(self, path, args=(), name='__main__'):
        path = Path(path).resolve()
        previous = sys.argv[:]
        namespace = {'__file__': str(path), '__name__': name, '__package__': None}
        sys.argv = [str(path), *map(str, args)]
        try:
            exec(self.code(path), namespace)
        except SystemExit as exc:
            if exc.code not in (None, 0):
                raise
        finally:
            sys.argv = previous
        return namespace

    def install(self):
        parent = self
        class Source(importlib.machinery.SourceFileLoader):
            def get_code(self, fullname):
                return parent.code(self.path)
        class Finder(importlib.abc.MetaPathFinder):
            def find_spec(self, fullname, path=None, target=None):
                spec = importlib.machinery.PathFinder.find_spec(fullname, path)
                if spec and spec.origin and spec.origin.endswith('.py'):
                    origin = Path(spec.origin).resolve()
                    if origin.is_relative_to(parent.trusted):
                        return importlib.util.spec_from_file_location(fullname, origin,
                            loader=Source(fullname, str(origin)),
                            submodule_search_locations=list(spec.submodule_search_locations) if spec.submodule_search_locations is not None else None)
                return None
        sys.meta_path.insert(0, Finder())
        sys.path.insert(0, str(self.trusted))
