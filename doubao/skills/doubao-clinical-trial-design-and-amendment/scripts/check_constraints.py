#!/usr/bin/env python3
"""Check explicitly extracted constraints; does not parse or certify a protocol."""
import ast
import json
import sys
from decimal import Decimal, InvalidOperation, localcontext


def same_value(left, right):
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(same_value(left[k], right[k]) for k in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(same_value(a, b) for a, b in zip(left, right))
    return left == right


def arithmetic(expression, inputs):
    if not isinstance(expression, str) or not expression or len(expression) > 1000:
        raise ValueError('算式需要非空字符串且不超过1000字符')
    if not isinstance(inputs, dict) or any(not isinstance(k, str) or not k.isidentifier() for k in inputs):
        raise ValueError('inputs需要变量名与有限数值的对象')
    values = {key: number(value) for key, value in inputs.items()}
    try:
        tree = ast.parse(expression, mode='eval')
        if sum(1 for _ in ast.walk(tree)) > 100:
            raise ValueError('算式过于复杂，另用适用计算工具')

        def visit(node):
            if isinstance(node, ast.Constant) and not isinstance(node.value, bool) and isinstance(node.value, (int, float)):
                return number(ast.get_source_segment(expression, node))
            if isinstance(node, ast.Name):
                if node.id not in values:
                    raise ValueError('未提供变量：' + node.id)
                return values[node.id]
            if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
                value = visit(node.operand)
                return value if isinstance(node.op, ast.UAdd) else -value
            if isinstance(node, ast.BinOp):
                a, b = visit(node.left), visit(node.right)
                if isinstance(node.op, ast.Add):
                    return a + b
                if isinstance(node.op, ast.Sub):
                    return a - b
                if isinstance(node.op, ast.Mult):
                    return a * b
                if isinstance(node.op, ast.Div):
                    return a / b
                if isinstance(node.op, ast.Pow) and b == b.to_integral_value() and -8 <= b <= 8:
                    return a ** int(b)
            raise ValueError('仅支持数值、已提供变量、加减乘除及−8到8整数次幂；不执行函数或代码')

        with localcontext() as context:
            context.prec = 50
            result = visit(tree.body)
        if not result.is_finite():
            raise ValueError('算式结果不是有限数值')
        return result
    except (SyntaxError, ArithmeticError) as exc:
        raise ValueError('算式无法计算：' + str(exc)) from exc


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError('数值必须是有限数字或数字字符串，不能是布尔值/空值')
    try:
        n = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError('无法解析数字') from exc
    if not n.is_finite():
        raise ValueError('不接受NaN或无穷大')
    return n


def nonempty_list(value, label):
    if not isinstance(value, list) or not value:
        raise ValueError(label + '必须是非空列表')
    return value


def check(data):
    kinds = {'sums', 'consistent', 'coverage', 'relations', 'arithmetic'}
    if not isinstance(data, dict) or set(data) - kinds:
        raise ValueError('顶层仅支持sums/consistent/coverage/relations/arithmetic')
    findings, checked, identifiers = [], 0, set()
    for kind, items in data.items():
        if not isinstance(items, list):
            raise ValueError(kind + '必须是列表')
        for item in items:
            if not isinstance(item, dict):
                raise ValueError('检查项必须是对象')
            identifier = item.get('id')
            if not isinstance(identifier, str) or not identifier or identifier in identifiers:
                raise ValueError('每项需要非空、全局唯一id')
            identifiers.add(identifier)
            checked += 1
            if kind == 'sums':
                allowed = {'id', 'total', 'parts', 'tolerance'}
                parts = nonempty_list(item['parts'], 'parts')
                tolerance = number(item.get('tolerance', 0))
                if tolerance < 0:
                    raise ValueError('tolerance不能小于0')
                actual, total = sum(map(number, parts)), number(item['total'])
                if abs(actual - total) > tolerance:
                    findings.append({'id': identifier, 'type': '合计不一致', 'actual': str(actual), 'declared': str(total)})
            elif kind == 'consistent':
                allowed = {'id', 'expected', 'occurrences'}
                expected = item['expected']
                if expected is None:
                    findings.append({'id': identifier, 'type': '目标值未确定'})
                for occurrence in nonempty_list(item['occurrences'], 'occurrences'):
                    if set(occurrence) != {'location', 'value'} or not occurrence['location']:
                        raise ValueError('occurrence需要location和value')
                    actual = occurrence['value']
                    # Type-strict comparison: preserve identifiers such as "016".
                    if expected is not None and not same_value(actual, expected):
                        findings.append({'id': identifier, 'type': '位置值不一致', **occurrence, 'expected': expected})
            elif kind == 'coverage':
                allowed = {'id', 'required', 'present'}
                required = nonempty_list(item['required'], 'required')
                present = item['present']
                if not isinstance(present, list) or any(not isinstance(v, str) or not v for v in required + present):
                    raise ValueError('coverage键必须是非空字符串列表')
                if len(required) != len(set(required)) or len(present) != len(set(present)):
                    raise ValueError('覆盖键重复，先核对矩阵粒度')
                missing = sorted(set(required) - set(present))
                if missing:
                    findings.append({'id': identifier, 'type': '缺少必需活动', 'missing': missing})
            elif kind == 'arithmetic':
                allowed = {'id', 'expression', 'inputs', 'reported', 'tolerance', 'unit', 'source'}
                if not item.get('unit') or not item.get('source'):
                    raise ValueError('算术核验需要unit及source，输入单位和来源另在工作记录保存')
                actual = arithmetic(item['expression'], item['inputs'])
                reported, tolerance = number(item['reported']), number(item.get('tolerance', 0))
                if tolerance < 0:
                    raise ValueError('tolerance不能小于0')
                if abs(actual - reported) > tolerance:
                    findings.append({'id': identifier, 'type': '算术结果不一致', 'calculated': str(actual),
                                     'reported': str(reported), 'unit': item['unit'], 'source': item['source']})
            else:
                allowed = {'id', 'left', 'op', 'right', 'unit', 'source'}
                if not item.get('unit') or not item.get('source'):
                    raise ValueError('关系检查需同一unit及规则来源source')
                a, b, op = number(item['left']), number(item['right']), item['op']
                operators = {'<': a < b, '<=': a <= b, '==': a == b, '>=': a >= b, '>': a > b}
                if op not in operators:
                    raise ValueError('op只支持< <= == >= >')
                if not operators[op]:
                    findings.append({'id': identifier, 'type': '给定关系不满足', 'left': str(a), 'op': op, 'right': str(b), 'unit': item['unit'], 'source': item['source']})
            if set(item) - allowed:
                raise ValueError(identifier + '包含不支持字段')
    if not checked:
        raise ValueError('未提供任何检查项，不能报告通过')
    return {'scope': '仅检查输入中显式提取的约束；不证明方案完整、医学正确或效能充分', 'checked': checked, 'status': 'issues' if findings else 'passed_extracted_checks', 'findings': findings}


def main():
    try:
        if len(sys.argv) != 2:
            raise ValueError('用法：python3 check_constraints.py input.json')
        with open(sys.argv[1], encoding='utf-8') as handle:
            result = check(json.load(handle))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1 if result['findings'] else 0
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(json.dumps({'status': 'invalid_input', 'error': str(exc)}, ensure_ascii=False))
        return 2


if __name__ == '__main__':
    sys.exit(main())
