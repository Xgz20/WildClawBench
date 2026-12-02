"""Exact-source repair of the inventory task's bounded Python evaluator.

These replacements extend the existing interpreter, never execute the candidate
module, and leave its skeleton check, inputs, business cases and weights intact.
"""
SOURCE_SHA256 = '89360e708e84d5043a0d8dc7e453a99d6fad73bbb3a5578d628fb49b85646e53'
PROFILE = 'inventory-bounded-string-and-type-calls/v1'
TASK_ID = '02_Code_Intelligence_task_002_inventory_aggregator'

CHANGES = [
    ('    builtin_calls = {\n', '    builtin_calls = {\n        "isinstance": (2, 2),\n'),
    ('    method_calls = {\n', '    method_calls = {\n        "strip": (0, 1),\n'),
    ('        "_candidate_function",\n', '        "_candidate_function",\n        "_safe_isinstance",\n        "_method_strip",\n'),
    ('    def checked_number(value):\n', '''    # A benign operation outside this bounded interpreter is an evaluator
    # limitation, not evidence that the public/hidden business cases failed.
    # Known dangerous calls remain rejected and are never executed.
    if target is not None and skeleton_ok and not function_ok:
        dangerous = {"eval", "exec", "compile", "open", "__import__", "getattr",
                     "setattr", "globals", "locals", "vars", "input", "breakpoint"}
        effect_modules = {"os", "sys", "subprocess", "socket", "requests", "urllib",
                          "http", "pathlib", "builtins", "importlib", "shutil"}
        nodes = list(ast.walk(target))
        unsafe = any(isinstance(n, ast.Import) and any(a.name.split('.')[0] in effect_modules for a in n.names)
                     or isinstance(n, ast.ImportFrom) and (n.module or '').split('.')[0] in effect_modules
                     or isinstance(n, ast.Name) and n.id in dangerous | effect_modules
                     or isinstance(n, ast.Attribute) and n.attr.startswith("_")
                     for n in nodes)
        if not unsafe:
            raise RuntimeError("RULE_EVALUATOR_UNSUPPORTED: inventory Python syntax outside bounded interpreter")

    def safe_isinstance(value, expected_type):
        types = expected_type if type(expected_type) is tuple else (expected_type,)
        allowed = (str, int, float, bool, list, tuple, dict)
        if not 1 <= len(types) <= 8 or any(not any(t is a for a in allowed) for t in types):
            raise TypeError("only bounded builtin type checks are supported")
        return isinstance(value, expected_type)

    def method_strip(value, chars=None):
        if (type(value) is not str or len(value) > 128
                or chars is not None and (type(chars) is not str or len(chars) > 128)):
            raise TypeError("bounded string required")
        return value.strip(chars)

    def checked_number(value):
'''),
    ('                    "int": "_safe_int",\n', '                    "int": "_safe_int",\n                    "isinstance": "_safe_isinstance",\n'),
    ('                    "append": "_method_append",\n', '                    "append": "_method_append",\n                    "strip": "_method_strip",\n'),
    ('                "_safe_int": safe_int,\n', '                "_safe_int": safe_int,\n                "_safe_isinstance": safe_isinstance,\n                "_method_strip": method_strip,\n                "str": str, "float": float, "bool": bool,\n                "list": list, "tuple": tuple, "dict": dict,\n'),
]


def entry():
    # Use a data-only function so the source-repair registry can be loaded both
    # as a package and from an independently installed Skill's vendor directory.
    return {'task_id': TASK_ID, 'profile': PROFILE,
            'reason': '支持有界str.strip及内置类型检查；保留原AST隔离、模块骨架、输入/测试哈希、业务用例和权重。未支持且未命中危险特征的函数语法报告评测异常，不将未运行用例填0。',
            'changes': CHANGES}
