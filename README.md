# ДЗ 6: статический анализ и CI

Запуск из корня проекта требует Python 3.12 и Java 17+ с модулем `java.sql`. В CI используется Temurin 21.

```bash
python3.12 -m venv ~/task6-venv
source ~/task6-venv/bin/activate
python -m pip install -r requirements.txt -r requirements-analysis.txt
python scripts/static_analysis.py
```

Порядок проверок: Black, Flake8, CCR001 (порог 7), Pyrefly, Vulture, Bandit, pytest. Первый ненулевой код прерывает запуск. Команды, вывод и коды записываются в `static-analysis.md`.

Системные тесты запускают JAR из `server/` на порту 7000 с временной БД. Перед тестами фикстура ждёт ответа `POST /account/balance` без действующей сессии. `SERVER_URL` переключает тесты на указанный сервер и отключает локальную фикстуру запуска.

Отдельный запуск Pyrefly 0.64.1 (0.48.1 не принимает `bad-override-param-name`):

```bash
pyrefly check --config pyrefly.toml --summary=full --min-severity=info
```

На `push` и `pull_request` [CI](.github/workflows/static-analysis.yml) публикует отчёт в Step Summary и как артефакт `static-analysis`, в том числе при ошибке.

[Разбор ошибок](docs/analysis.md) и [сохранённый лог локального прогона](docs/logs/after/static-analysis.md). Для сдачи нужен `GitHubURL.txt` с публичной ссылкой.
