# Задача об отсутствии трёх точек на одной прямой (задача Генри Дьюдени) — статьи и препринты

[English version](README.md)

Репозиторий содержит препринты математических статей, исходники LaTeX, скомпилированные PDF, наборы координат и скрипты независимой верификации по проблеме **no-three-in-line** (размещение максимального числа точек на решётке $n \times n$ без трёх коллинеарных).

**Автор:** Александр Захаров (Alexander Zakharov)

## Статьи и препринты

| Статья | Версия / тег | Описание и материалы |
|---|---|---|
| [Найдена конфигурация из 148 точек без трёх на одной прямой на решётке 75×75 (C148)](papers/crystal-75-c148/) | [тег `v6`](https://github.com/alexzah-droid/no-three-in-line-problem-papers/tree/v6/papers/crystal-75-c148) | Неприводимый чистый кристалл $C_{148}$ из $148 = 2n - 2$ точек ($T(S) = 0$) на решётке $75 \times 75$. Русская версия: [PDF](papers/crystal-75-c148/c148_ru.pdf), [TeX](papers/crystal-75-c148/c148_ru.tex); английская версия: [PDF](papers/crystal-75-c148/c148_en.pdf), [TeX](papers/crystal-75-c148/c148_en.tex); [координаты](papers/crystal-75-c148/data/c148_coords.txt), [скрипт проверки `verify.py`](papers/crystal-75-c148/code/verify.py). |
| [Order-Preserving Local Grid Refinement for Two-Pass Lower Bounds in the No-Three-in-Line Problem (R002)](papers/order-preserving-grid-refinement/) | Препринт v5.1 (21 дек. 2026) | Статья R002 о сохраняющем порядок локальном измельчении решётки для двупроходных нижних оценок (конструкция mod-17, $p = 17$, поправка `Y7`): [PDF](papers/order-preserving-grid-refinement/mod17.pdf), [TeX](papers/order-preserving-grid-refinement/mod17.tex). |

## Структура репозитория

- `papers/` — исходники LaTeX, скомпилированные PDF, наборы данных и код проверки (по отдельной папке на каждую статью)
- `pdf/` — общая директория для скомпилированных PDF-препринтов
- `data/` — общие наборы координат и инвариантов конфигураций
- `code/` — общие скрипты независимой проверки и вспомогательные утилиты

## Лицензия

Материалы распространяются под лицензией [MIT License](LICENSE).
