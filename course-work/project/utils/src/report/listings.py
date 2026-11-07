import ast
from pathlib import Path

from report.paths import GENERATED, PROJECT

OUT = GENERATED / "listings"

APPENDICES = {
    "simulation": [
        ("Просування часу і зміна стану мережі за алгоритмами 3.1 і 3.2",
         "engine/src/spn/simulator.py", ["_by_priority", "Simulator"]),
        ("Позиція і перехід мережі Петрі",
         "engine/src/spn/net.py", ["Place", "Transition"]),
        ("Генерація деталей і побудова мережі конвеєра",
         "model/src/conveyor/net.py", ["NewPart", "build"]),
        ("Збір статистики вихідних змінних",
         "model/src/conveyor/stats.py", ["ConveyorStats"]),
    ],
    "experiments": [
        ("Варіанти верифікації та перевірка результатів",
         "analysis/src/verification/verify.py", ["Variant", "VARIANTS", "check"]),
        ("Незалежна подієва модель конвеєра",
         "analysis/src/verification/des.py", ["run"]),
    ],
}  # fmt: skip


def _name(node: ast.stmt) -> str | None:
    if isinstance(node, ast.FunctionDef | ast.ClassDef):
        return node.name
    if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
        return node.targets[0].id
    return None


def extract(path: Path, names: list[str]) -> str:
    source = path.read_text()
    lines = source.splitlines()
    nodes = {_name(n): n for n in ast.parse(source).body}
    parts = []
    for name in names:
        node = nodes[name]
        first = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
        parts.append("\n".join(lines[first - 1 : node.end_lineno]))
    return "\n\n\n".join(parts) + "\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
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
