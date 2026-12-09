"""Проверки конвертера через стандартные потоки."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

MAIN = Path(__file__).resolve().parents[1] / "src" / "main.py"
SUCCESS = 0
INPUT_ERROR = 1


def run_config(source):
    """Запускает конвертер с переданным входным текстом."""
    return subprocess.run(
        [sys.executable, str(MAIN)],
        input=source,
        encoding="utf-8",
        capture_output=True,
        check=False,
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("0b101", 5),
        ("0B10", 2),
        ('"Это строка"', "Это строка"),
        (r'"кавычка: \" и перенос: \n"', 'кавычка: " и перенос: \n'),
        ("array()", []),
        ("struct {}", {}),
        ("array(0b0, array(0b1))", [0, [1]]),
        (
            'struct { key_1 = array(0b10, struct {Name2 = "да"}) }',
            {"key_1": [2, {"Name2": "да"}]},
        ),
    ],
)
def test_values(source, expected):
    """Проверяет все виды литералов, имена и вложенные коллекции."""
    result = run_config(source)
    assert result.returncode == SUCCESS
    assert result.stderr == ""
    assert json.loads(result.stdout) == expected


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("#[base 1 +]", 6),
        ("#[base 0B11 -]", 2),
        ("#[base 0b10 *]", 10),
        ("#[base 2 /]", 2.5),
        ('#[label "ской" concat()]', "морской"),
        ("#[base 3 min()]", 3),
        ("#[base 7 min()]", 5),
        ("#[base 2 + 3 *]", 21),
    ],
)
def test_operations_in_nested_values(expression, expected):
    """Вычисляет каждую операцию внутри массива в словаре."""
    source = f'''
        set base = 0b101
        set label = "мор"
        struct {{ result = array({expression}) }}
    '''
    result = run_config(source)
    assert result.returncode == SUCCESS
    assert result.stderr == ""
    assert json.loads(result.stdout) == {"result": [expected]}


def test_constants_in_declarations():
    """Вычисляет объявления по порядку и подставляет целые коллекции."""
    source = """
        set rate = 0b10
        set doubled = #[rate 2 *]
        set rates = array(#[rate], #[doubled])
        set report = struct { rates = #[rates] }
        #[report]
    """
    result = run_config(source)
    assert result.returncode == SUCCESS
    assert result.stderr == ""
    expected = {"rates": [2, 4]}
    assert json.loads(result.stdout) == expected


@pytest.mark.parametrize(
    "source",
    [
        "",
        "0b102",
        "15",
        "struct { _key = 0b1 }",
        "array(0b0 0b1)",
        "struct { key = 0b1",
        r'"\q"',
        "setx = 0b1 #[x]",
        "#[0b1 2 %]",
        "#[0b1 2 +",
    ],
)
def test_syntax_errors(source):
    """Сообщает об ошибке грамматики и оставляет stdout пустым."""
    result = run_config(source)
    assert result.returncode == INPUT_ERROR
    assert result.stdout == ""
    assert "Синтаксическая ошибка" in result.stderr


def test_syntax_error_position():
    """Указывает строку и столбец неправильного имени."""
    result = run_config("struct {\n  _key = 0b1\n}")
    assert result.returncode == INPUT_ERROR
    assert "строке 2, столбце 3" in result.stderr


def test_syntax_error_at_end_of_input():
    """Указывает конец ввода, когда закрывающая скобка отсутствует."""
    result = run_config("struct {\n  key = 0b1\n")
    assert result.returncode == INPUT_ERROR
    assert result.stdout == ""
    assert "строке 3, столбце 1" in result.stderr
    assert "Неожиданный конец ввода" in result.stderr


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("#[missing]", "не объявлена"),
        ("set x = 0b1 set x = 0b0 #[x]", "уже объявлена"),
        ("#[1 0 /]", "Деление на ноль"),
        ("#[1 +]", "не хватает операндов"),
        ("#[1 2]", "ровно одно значение"),
        ('#["x" 1 min()]', "нужны два числа"),
        ("#[1 2 concat()]", "нужны две строки"),
    ],
)
def test_evaluation_errors(source, message):
    """Проверяет сообщения об ошибках констант и операций."""
    result = run_config(source)
    assert result.returncode == INPUT_ERROR
    assert result.stdout == ""
    assert message in result.stderr
