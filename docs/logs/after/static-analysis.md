# Результаты статического анализа и тестов

## 1. Black

Код завершения: **0**

```text
$ black --check --diff .
All done! ✨ 🍰 ✨
19 files would be left unchanged.
```

## 2. Flake8

Код завершения: **0**

```text
$ flake8 src --extend-ignore=CCR001

```

## 3. Flake8 Cognitive Complexity

Код завершения: **0**

```text
$ flake8 src --require-plugins=flake8-cognitive-complexity --select=CCR001 --max-cognitive-complexity=7

```

## 4. Pyrefly

Код завершения: **0**

```text
$ pyrefly check --config pyrefly.toml --summary=full --min-severity=info --python-interpreter-path <VENV>/bin/python
 INFO Checking project configured at `<PROJECT>/pyrefly.toml`
 INFO 0 errors
 INFO 11 modules (54 dependent modules); 30,548 lines (617 lines in your project, 29,931 lines in dependencies); took 0.28s; memory (physical 92.1 MiB)
```

## 5. Vulture

Код завершения: **0**

```text
$ vulture src vulture_whitelist.py

```

## 6. Bandit

Код завершения: **0**

```text
$ bandit -r src
[main]	INFO	profile include tests: None
[main]	INFO	profile exclude tests: None
[main]	INFO	cli include tests: None
[main]	INFO	cli exclude tests: None
[main]	INFO	running on Python 3.12.13
Run started:2026-12-13 19:02:34.908592+00:00

Test results:
	No issues identified.

Code scanned:
	Total lines of code: 515
	Total lines skipped (#nosec): 0
	Total potential issues skipped due to specifically being disabled (e.g., #nosec BXXX): 0

Run metrics:
	Total issues (by severity):
		Undefined: 0
		Low: 0
		Medium: 0
		High: 0
	Total issues (by confidence):
		Undefined: 0
		Low: 0
		Medium: 0
		High: 0
Files skipped (0):
```

## 7. Pytest

Код завершения: **0**

```text
$ <VENV>/bin/python -m pytest -p no:cacheprovider
============================= test session starts ==============================
platform linux -- Python 3.12.13, pytest-8.1.1, pluggy-1.7.0
rootdir: <PROJECT>
configfile: pytest.ini
testpaths: tests
plugins: platformdirs-4.14.10
collected 83 items

tests/ru/hse/TestOperationResponse.py ...........                        [ 13%]
tests/ru/hse/client/TestServerClientSystem.py ...                        [ 16%]
tests/ru/hse/client/TestServerlessAccountManagerAuth.py ..............   [ 33%]
tests/ru/hse/client/TestServerlessAccountModuleData.py ................. [ 54%]
                                                                         [ 54%]
tests/ru/hse/client/TestServerlessClientIntegrationAuth.py ............  [ 68%]
tests/ru/hse/client/TestServerlessClientIntegrationData.py ............. [ 84%]
.............                                                            [100%]

============================== 83 passed in 7.23s ==============================
```
