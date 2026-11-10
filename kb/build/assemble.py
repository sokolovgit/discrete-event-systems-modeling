import os
import pathlib
import re

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
ORDER = [
    ("formulas", "kb/formulas.md"),
    ("algorithms", "kb/algorithms.md"),
    ("glossary", "kb/glossary.md"),
    ("ref-oop-design", "kb/reference/simulation-oop-design.md"),
    ("ref-petriobj", "kb/reference/petriobj-library.md"),
    ("ref-petrisim", "kb/reference/petrisim-api.md"),
    ("ref-infarc", "kb/reference/information-arc.md"),
    ("ref-factorial", "kb/reference/factorial-experiment.md"),
    ("ref-benchmark", "kb/reference/qn-benchmark.md"),
    ("coursework", "kb/coursework/README.md"),
    ("coursework-oral", "kb/coursework/lecturer-requirements.md"),
    ("exam", "kb/exam.md"),
    ("errors", "kb/source-errors.md"),
]
ASSEMBLED = {p: a for a, p in ORDER}


def fix_links(s, srcdir):
    """srcdir — тека вихідного .md відносно кореня репо, напр. 'kb' або 'kb/coursework'.
    Посилання зводимо до шляху від кореня, далі — або якір у зібраному HTML,
    або шлях відносно kb/build/, де лежить kb.html."""

    def repl(m):
        text, url = m.group(1), m.group(2)
        angled = url.startswith("<") and url.endswith(">")
        if angled:
            url = url[1:-1]
        base, _, frag = url.partition("#")
        if url.startswith(("http", "#")):
            return m.group(0)
        root = os.path.normpath(os.path.join(srcdir, base))  # напр. kb/formulas.md
        if root in ASSEMBLED:  # крос-посилання між зібраними файлами
            return f"[{text}](#{ASSEMBLED[root]})"
        if root.startswith("kb/"):  # файл на диску: kb.html лежить у kb/build/
            target = f"../{root[3:]}{'#' + frag if frag else ''}"
            return f"[{text}](<{target}>)" if angled else f"[{text}]({target})"
        return m.group(0)

    return re.sub(r"\[([^\]]*)\]\(([^)]+)\)", repl, s)


out = [
    """# База знань курсу

**Комп'ютерне моделювання дискретно-подійних систем** — КПІ ім. Ігоря Сікорського,
4 курс, 1 семестр. Лектор — І.В.Стеценко.

> Згенеровано з `kb/*.md`. Формули набрані MathML — працює офлайн, без інтернету.
> Посилання на конспекти окремих слайдів ведуть до `.md`-файлів у репозиторії.
> Перезбирання: `./kb/build.sh`
"""
]
for anchor, path in ORDER:
    body = pathlib.Path(path).read_text(encoding="utf-8")
    body = re.sub(r"\A---\n.*?\n---\n", "", body, flags=re.S)  # прибрати YAML-фронтматер
    # прибрати перший заголовок H1 — замінимо власним із якорем
    m = re.match(r"#\s+(.+?)\n", body.lstrip("\n"))
    body = body.lstrip("\n")
    title = m.group(1) if m else os.path.basename(path)
    if m:
        body = body[m.end() :]
    out.append(f"\n\n# {title} {{#{anchor}}}\n\n" + fix_links(body, os.path.dirname(path)))
print("\n".join(out))
