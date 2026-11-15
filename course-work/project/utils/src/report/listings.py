import ast
import re
from pathlib import Path

from report.paths import GENERATED, PROJECT

OUT = GENERATED / "listings"
_PRAGMA = re.compile(r"  # (fmt: skip|noqa[^\n]*)$", re.MULTILINE)

APPENDICES = {
    "simulation": [
        ("Просування часу і зміна стану мережі за алгоритмами 3.1 і 3.2",
         "engine/src/spn/simulator.py",
         ["SIMULTANEITY", "_Event", "_by_index", "_by_entry", "_by_priority", "Simulator"]),
        ("Позиція, перехід і мережа Петрі",
         "engine/src/spn/net.py", ["Place", "Transition", "Net"]),
        ("Маркер-деталь і джерело деталей",
         "engine/src/spn/part.py", ["Part", "PartSource"]),
        ("Затримки переходів",
         "engine/src/spn/delay.py",
         ["exponential", "Delay", "Constant", "Exponential", "FromPart"]),
        ("Спостерігач подій і протокол подій",
         "engine/src/spn/observers.py", ["Observer", "TraceRecord", "Tracer"]),
        ("Параметри конвеєра",
         "model/src/conveyor/params.py", ["ConveyorParams"]),
        ("Генерація деталей і побудова мережі конвеєра",
         "model/src/conveyor/net.py", ["NewPart", "ConveyorNet", "build"]),
        ("Збір статистики вихідних змінних",
         "model/src/conveyor/stats.py", ["ConveyorResult", "ConveyorStats"]),
        ("Прогін і серія прогонів",
         "model/src/conveyor/run.py", ["simulate", "Run", "replications", "run_all", "_execute"]),
    ],
    "experiments": [
        ("Варіанти верифікації та перевірка результатів",
         "analysis/src/verification/verify.py", ["Variant", "VARIANTS", "check"]),
        ("Тривалість експерименту за пробними траєкторіями",
         "analysis/src/experiments/experiments.py", ["_trajectory", "duration"]),
        ("Перехідний період за середніми у вікнах",
         "analysis/src/experiments/experiments.py", ["windowed", "transient", "late_start"]),
        ("Базова серія, автокореляція і частки за кількістю повернень",
         "analysis/src/experiments/experiments.py", ["base_runs", "_acf", "cycle_shares"]),
        (r"Перевірка гіпотези про закон розподілу за критерієм $\chi^2$",
         "analysis/src/experiments/experiments.py", ["chi2_test", "_merge"]),
        ("Вибірка і закон розподілу кількості зайнятих пристроїв",
         "analysis/src/experiments/experiments.py", ["BusySampler", "_busy_series", "busy_runs",
                                                     "binomial_test"]),
        ("Суміш зсунутих експоненціальних законів і нормальність завантаження",
         "analysis/src/experiments/experiments.py", ["_shift", "mixture_cdf", "mixture_test",
                                                     "normal_test"]),
        ("Серія прогонів, дисперсійний аналіз і різниця на однакових зернах",
         "analysis/src/experiments/experiments.py", ["series", "anova", "difference"]),
        ("Перебір розміщень буферів з відсіюванням",
         "analysis/src/experiments/experiments.py", ["placements", "screen", "shortlist"]),
        ("Складові середнього часу перебування",
         "analysis/src/experiments/experiments.py", ["decomposition"]),
        ("Умови і серія пробного запуску пропозицій",
         "analysis/src/experiments/proposals.py", ["VARIANTS", "LOADS", "conditions", "settings",
                                                   "_series"]),
    ],
}  # fmt: skip


def _name(node: ast.stmt) -> str | None:
    if isinstance(node, ast.FunctionDef | ast.ClassDef):
        return node.name
    if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
        return node.targets[0].id
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return node.target.id
    return None


def extract(path: Path, names: list[str]) -> str:
    source = path.read_text()
    lines = source.splitlines()
    nodes = {_name(n): n for n in ast.parse(source).body}
    parts = []
    for name in names:
        node = nodes[name]
        first = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
        fragment = "\n".join(lines[first - 1 : node.end_lineno])
        parts.append(_PRAGMA.sub("", fragment))
    return "\n\n\n".join(parts) + "\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.py"):
        old.unlink()
    for appendix, fragments in APPENDICES.items():
        tex = ["% Згенеровано report.listings — не редагувати вручну."]
        for k, (title, file, names) in enumerate(fragments, 1):
            out = OUT / f"{appendix}-{k}.py"
            out.write_text(extract(PROJECT / file, names))
            tex.append(rf"\codefragment{{{title}}}{{{file}}}{{listings/{out.name}}}")
        (GENERATED / f"listing-{appendix}.tex").write_text("\n".join(tex) + "\n")
        print(f"→ {GENERATED / f'listing-{appendix}.tex'}")


if __name__ == "__main__":
    main()
