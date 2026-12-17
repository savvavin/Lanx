# LANX

Система проверки решений на Python задач по программированию. На данный момент готово базовое окружение.

## Локальный запуск тестов

Необходим Python 3.14 и pip 25.1 или новее.

Команды выполняются из корня проекта.

```
python3 -m venv .venv
.venv/bin/python -m pip install --group test
.venv/bin/python -m pytest
```
