# Порядкосохраняющее локальное измельчение сетки для двухпроходных нижних оценок в задаче no-three-in-line

*Order-Preserving Local Grid Refinement for Two-Pass Lower Bounds in the No-Three-in-Line Problem — приложение к конструкции mod-17 ($p = 17$)*

- **Автор:** Александр Захаров (Alexander Zakharov)
- **Версия:** Preprint v5.1 (21 декабря 2026) — [тег `opgr-v5.1`](https://github.com/alexzah-droid/no-three-in-line-problem-papers/tree/opgr-v5.1/papers/order-preserving-grid-refinement)
- **Параметр конструкции:** mod-17 ($p = 17$)
- **Статус:** ready for submission to Thomas Prellberg (готов к отправке Томасу Преллбергу)
- **Папка в репозитории:** [papers/order-preserving-grid-refinement](https://github.com/alexzah-droid/no-three-in-line-problem-papers/tree/opgr-v5.1/papers/order-preserving-grid-refinement)

## Аннотация и обзор

Изменение плотности второго прохода на поздней стадии сохраняет стоимости блокировки для более ранних приёмников. В статье приведено целочисленное измельчение сетки, сохраняющее порядок прохода, включая равенства времён. Для mod-17 ($p = 17$) конструкции `radon_spectrist` это позволяет переиспользовать грубый сертификат и проверить семиклеточную поправку (`Y7`) на вдвое более мелкой сетке, начиная со 198 приёмных треугольников.

При условии критерия упорядоченного прохода Преллберга и четырёх нормированных угловых оценок не выше 1 получена условная нижняя оценка
$$\liminf_{n\to\infty} \frac{D(n)}{n} > 1.568334666$$
с угловым запасом более $1.39 \cdot 10^{-9}$ (и строгая оценка $1.568334667657704$ при более точных угловых границах). Отдельно решена линейная экстремальная задача: при фиксации внутреннего квадрата $92 \times 92$ таблицы `Y77` с точностью до масштаба максимальная допустимая линейными тестами масса равна $361423861 / 230299656$ при произвольных плотностях снаружи; также решена осевая задача для произвольных прямоугольных внутренностей.

## Состав файлов

- `mod17.tex` — автономный исходник LaTeX (Preprint v5.1)
- `mod17.pdf` — скомпилированный PDF (собран через Tectonic)
- `docs/` — заметки по верификации из библиографии (`AUDIT.md`, `GEOMETRY.md`)
- `data/` — патчи таблиц (`y7.json`, `y77.json`), манифесты контрольных сумм (`SHA256SUMS`, `UPSTREAM.sha256`, `GENERATED.sha256`) и эталонные журналы повторов (`logs/`)
- `code/` — точка входа верификатора (`verify.py`), вспомогательные модули (`lib/`) и независимые скрипты проверки утверждений статьи (`paper_checks/`: `check.py`, `check_optimum.py`, `check_axis.py`, `check_axis_lp.py`, `check_boxes.py`, `check_source.py`, `independent.py`, `strip_kernel.cpp` и др.)
- `README.md` — английская версия описания

## Сборка PDF

```bash
tectonic mod17.tex
```

(Также собирается двойным прогоном `pdflatex mod17.tex`.)

## Верификация

Из каталога `papers/order-preserving-grid-refinement/`:

```bash
sha256sum -c data/SHA256SUMS
python3 -B code/verify.py quick
# Подставьте WORK из вывода verify.py quick:
python3 -B code/paper_checks/check.py WORK
python3 -B code/paper_checks/check_optimum.py WORK/base/m85_p17_cert_final_96.dat data
python3 -B code/paper_checks/check_axis.py
python3 -B code/paper_checks/check_axis_lp.py
python3 -B code/paper_checks/check_source.py
python3 -B code/paper_checks/test_independent.py
```
