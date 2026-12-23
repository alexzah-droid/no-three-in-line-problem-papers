# Задача об отсутствии трёх точек на одной прямой (задача Генри Дьюдени) — статьи и препринты

[English version](README.md)

Репозиторий содержит препринты математических статей, исходники LaTeX, скомпилированные PDF, наборы координат и скрипты независимой верификации по проблеме **no-three-in-line** (размещение максимального числа точек на решётке $n \times n$ без трёх коллинеарных).

**Автор:** Александр Захаров (Alexander Zakharov)

## Статьи и препринты

| Статья | Версия / тег | Описание и материалы |
|---|---|---|
| [Найдена конфигурация из 148 точек без трёх на одной прямой на решётке 75×75 (C148)](papers/crystal-75-c148/) | [тег `v6`](https://github.com/alexzah-droid/no-three-in-line-problem-papers/tree/v6/papers/crystal-75-c148) | Неприводимый чистый кристалл $C_{148}$ из $148 = 2n - 2$ точек ($T(S) = 0$) на решётке $75 \times 75$. Русская версия: [PDF](papers/crystal-75-c148/c148_ru.pdf), [TeX](papers/crystal-75-c148/c148_ru.tex); английская версия: [PDF](papers/crystal-75-c148/c148_en.pdf), [TeX](papers/crystal-75-c148/c148_en.tex); [координаты](papers/crystal-75-c148/data/c148_coords.txt), [скрипт проверки `verify.py`](papers/crystal-75-c148/code/verify.py). |
| [Order-Preserving Local Grid Refinement for Two-Pass Lower Bounds in the No-Three-in-Line Problem](papers/order-preserving-grid-refinement/) | [тег `opgr-v5.1`](https://github.com/alexzah-droid/no-three-in-line-problem-papers/tree/opgr-v5.1/papers/order-preserving-grid-refinement) (21 дек. 2026) | Препринт о сохраняющем порядок локальном измельчении решётки для двухпроходных нижних оценок (конструкция mod-17, $p = 17$, поправка `Y7`): [PDF](papers/order-preserving-grid-refinement/mod17.pdf), [TeX](papers/order-preserving-grid-refinement/mod17.tex). |
| [Improved Lower Bounds for 35 Instances of the No-Three-in-Line Problem](papers/ntil-tabu-records/) | 23 дек. 2026 (EN / RU) | Улучшение нижних оценок для 35 размеров решётки $106 \le n \le 198$ (+63 точки суммарно, максимальный прирост +6 до $D(175) \ge 318$) с помощью tabu-поиска, кроппинга и паддинга. EN: [PDF](papers/ntil-tabu-records/ntil_tabu_en.pdf), [TeX](papers/ntil-tabu-records/ntil_tabu_en.tex); RU: [PDF](papers/ntil-tabu-records/ntil_tabu_ru.pdf), [TeX](papers/ntil-tabu-records/ntil_tabu_ru.tex); [RLE-конфигурации](papers/ntil-tabu-records/data/records/), [`check.py`](papers/ntil-tabu-records/code/check.py), [`REPRODUCE.md`](papers/ntil-tabu-records/REPRODUCE.md). |
| [Local Augmentation and Linear Programming for Near-Extremal No-Three-in-Line Configurations](papers/2026-12-23-lp-near-extremal/) | v5 · 23 дек. 2026 (EN) | Линейное программирование, локальные замены и восстановление по части точек для 11 почти экстремальных конфигураций ($n = 75$ и $n \in \{90, 92, 94, 96, 98\}$) — [PDF](papers/2026-12-23-lp-near-extremal/lp_near_extremal_en.pdf), [TeX](papers/2026-12-23-lp-near-extremal/lp_near_extremal_en.tex), [RLE-данные](papers/2026-12-23-lp-near-extremal/data/), [T148](papers/2026-12-23-lp-near-extremal/thomas/), [`verify_rle.py`](papers/2026-12-23-lp-near-extremal/code/verify_rle.py), [`REPRODUCE.md`](papers/2026-12-23-lp-near-extremal/REPRODUCE.md). |

## Структура репозитория

- `papers/` — исходники LaTeX, скомпилированные PDF, наборы данных и код проверки (по отдельной автономной папке на каждую статью)

## Лицензия

Материалы распространяются под лицензией [MIT License](LICENSE).
