#!/bin/bash
# Скрипт для запуску Twitter Bot з віртуальним середовищем

# Перехід до директорії проекту
cd "$(dirname "$0")"

# Активація віртуального середовища
source venv/bin/activate

# Запуск програми
python start.py "$@"
