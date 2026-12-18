# LANX

Система проверки решений на Python задач по программированию.

На данный момент имеется возможность проверить решение на наборе тестов и получить вердикт.

## Локальный запуск тестов

Необходим Python 3.14 и pip 25.1 или новее.

Команды выполняются из корня проекта.

```
python3 -m venv .venv
.venv/bin/python -m pip install --group test
.venv/bin/python -m pytest
```

## Локальный запуск скрипта

- LocalRunner запускает собственные доверенные Python-скрипты на Linux. Например, examples/sum_two_numbers.py
- Из корня проекта запустить `.venv/bin/python`, импортировать Path, LocalRunner, RunLimits, затем вызвать `LocalRunner().run` с путем к скрипту, вводом `'2 3\n'` и `RunLimits(2, 1024)`. Тогда ожидаемые поля результата -- EXITED, код 0 и stdout='5\n'
- Ограничивается: две секунды, 1024 байта -- общий лимит stdout и stderr. При таймауте или превышении вывода Runner останавливает группу процесса. Пиковая память при этом возвращается как None.
```py
from pathlib import Path
from lanx.judge.runners.local import LocalRunner
from lanx.judge.runners.models import RunLimits
```

## Проверка решения через терминал

```
.venv/bin/python -m lanx.judge.cli examples/sum_problem.json examples/sum_two_numbers.py
```

- Первый путь -- JSON с задачей, входами и эталонными выходами, второй -- доверенный Python скрипт, который мы проверяем.
- Для данного примера ожидается `verdict=OK, passed_tests=2, failed_test_number=None`. Поле `max_wall_time_ms` показывает время самого долгого запуска в миллисекундах.
- По умолчанию CLI сравнивает вывод по токенам. На каждый тест отводится две секунды и один МиБ суммарного вывода.
