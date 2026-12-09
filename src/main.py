"""Конвертер учебного конфигурационного языка в JSON."""

import json
import sys
from pathlib import Path

from lark import Lark, Transformer, v_args
from lark.exceptions import UnexpectedInput, UnexpectedToken, VisitError

from expressions import evaluate

GRAMMAR = Path(__file__).with_name("grammar.lark")
PARSER = Lark.open(str(GRAMMAR), parser="lalr", maybe_placeholders=False)


@v_args(inline=True)
class ConfigTransformer(Transformer):
    """Преобразует дерево разбора в значения Python."""

    def __init__(self):
        """Создаёт таблицу констант для одного документа."""
        super().__init__()
        self.constants = {}

    def start(self, *items):
        """Возвращает итоговое значение после обработки объявлений."""
        return items[-1]

    def declaration(self, name, value):
        """Записывает вычисленное значение новой константы."""
        if name in self.constants:
            raise ValueError(f"Константа «{name}» уже объявлена.")
        self.constants[name] = value

    def reference(self, name):
        """Подставляет значение ранее объявленной константы."""
        if name not in self.constants:
            raise ValueError(f"Константа «{name}» не объявлена.")
        return self.constants[name]

    def expression(self, *items):
        """Вычисляет значение постфиксного выражения."""
        return evaluate(items)

    def binary(self, token):
        """Переводит двоичный литерал в целое число."""
        return int(token, base=2)

    def decimal(self, token):
        """Читает десятичный операнд выражения."""
        return int(token)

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


def report_syntax_error(source, error):
    """Печатает позицию ошибки, включая конец незавершённого ввода."""
    if isinstance(error, UnexpectedToken) and error.token.type == "$END":
        line = source.count("\n") + 1
        column = len(source.rsplit("\n", 1)[-1]) + 1
        detail = "Неожиданный конец ввода."
    else:
        line, column = error.line, error.column
        detail = error.get_context(source).rstrip("\n")

    print(
        f"Синтаксическая ошибка в строке {line}, столбце {column}.",
        file=sys.stderr,
    )
    print(detail, file=sys.stderr)


def main():
    """Читает стандартный ввод и выводит JSON или сообщение об ошибке."""
    source = sys.stdin.read()
    try:
        tree = PARSER.parse(source)
        value = ConfigTransformer().transform(tree)
        result = json.dumps(value, indent=2, allow_nan=False)
    except UnexpectedInput as error:
        report_syntax_error(source, error)
        return 1
    except VisitError as error:
        print(f"Ошибка вычисления. {error.orig_exc}", file=sys.stderr)
        return 1
    except ValueError as error:
        print(f"Ошибка преобразования в JSON. {error}", file=sys.stderr)
        return 1
    print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
