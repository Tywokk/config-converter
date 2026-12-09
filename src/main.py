"""Конвертер учебного конфигурационного языка в JSON."""

import json
import sys
from pathlib import Path

from lark import Lark, Transformer, v_args
from lark.exceptions import UnexpectedInput

GRAMMAR = Path(__file__).with_name("grammar.lark")
PARSER = Lark.open(str(GRAMMAR), parser="lalr", maybe_placeholders=False)


@v_args(inline=True)
class ConfigTransformer(Transformer):
    """Преобразует дерево разбора в значения Python."""

    def binary(self, token):
        """Переводит двоичный литерал в целое число."""
        return int(token, base=2)

    def string(self, token):
        """Декодирует строку в двойных кавычках."""
        return json.loads(token)

    def array(self, *values):
        """Собирает значения массива по порядку."""
        return list(values)

    def field(self, name, value):
        """Возвращает пару из имени поля и его значения."""
        return str(name), value

    def structure(self, *fields):
        """Собирает словарь из пар имени и значения."""
        return dict(fields)


def main():
    """Читает стандартный ввод и выводит JSON или сообщение об ошибке."""
    source = sys.stdin.read()
    try:
        tree = PARSER.parse(source)
        value = ConfigTransformer().transform(tree)
        result = json.dumps(value, indent=2)
    except UnexpectedInput as error:
        print(
            f"Синтаксическая ошибка в строке {error.line}, "
            f"столбце {error.column}.",
            file=sys.stderr,
        )
        print(error.get_context(source), file=sys.stderr, end="")
        return 1
    print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
