"""Вычисление постфиксных выражений над значениями конфигурации."""

from operator import add, mul, sub, truediv

from lark import Token

NUMERIC_OPERATIONS = {
    "+": add,
    "-": sub,
    "*": mul,
    "/": truediv,
    "min()": min,
}
OPERAND_COUNT = 2
RESULT_COUNT = 1


def apply_operator(operator, left, right):
    """Проверяет типы операндов и применяет операцию."""
    if operator == "concat()":
        if not all(isinstance(value, str) for value in (left, right)):
            raise ValueError("Для concat() нужны две строки.")
        return left + right

    if not all(isinstance(value, (int, float)) for value in (left, right)):
        raise ValueError(f"Для {operator} нужны два числа.")
    try:
        return NUMERIC_OPERATIONS[operator](left, right)
    except ZeroDivisionError as error:
        raise ValueError("Деление на ноль.") from error


def evaluate(items):
    """Складывает операнды в стек и снимает их при встрече операции."""
    stack = []
    for item in items:
        if isinstance(item, Token):
            if len(stack) < OPERAND_COUNT:
                raise ValueError(f"Для {item} не хватает операндов.")
            right = stack.pop()
            left = stack.pop()
            stack.append(apply_operator(item, left, right))
        else:
            stack.append(item)

    if len(stack) != RESULT_COUNT:
        raise ValueError("Выражение должно дать ровно одно значение.")
    return stack[0]
