import re, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
ORDER = [
    ("formulas",   "kb/formulas.md"),
    ("algorithms", "kb/algorithms.md"),
    ("glossary",   "kb/glossary.md"),
    ("ref-petriobj","kb/reference/petriobj-library.md"),
    ("ref-petrisim","kb/reference/petrisim-api.md"),
    ("ref-infarc", "kb/reference/information-arc.md"),
    ("ref-factorial","kb/reference/factorial-experiment.md"),
    ("ref-benchmark","kb/reference/qn-benchmark.md"),
    ("errors",     "kb/source-errors.md"),
]
ANCHOR = {os.path.basename(p): a for a, p in ORDER}
ANCHOR["formulas.md"]="formulas"; ANCHOR["glossary.md"]="glossary"; ANCHOR["algorithms.md"]="algorithms"

def fix_links(s):
    def repl(m):
        text, url = m.group(1), m.group(2)
        base = url.split('#')[0]
        if base.startswith(('http','#')): return m.group(0)
        name = os.path.basename(base)
        if name in ANCHOR:                       # крос-посилання між зібраними файлами
            return f"[{text}](#{ANCHOR[name]})"
        if base.startswith(('pages/','nets/','../')):   # файли на диску
            rel = base if base.startswith('../') else '../'+base
            return f"[{text}]({rel})"
        if base.startswith('reference/'):
            return f"[{text}](../{base})"
        return m.group(0)
    return re.sub(r'\[([^\]]*)\]\(([^)]+)\)', repl, s)

out = ["""# База знань курсу

**Комп'ютерне моделювання дискретно-подійних систем** — КПІ ім. Ігоря Сікорського,
4 курс, 1 семестр. Лектор — І.В.Стеценко.

> Згенеровано з `kb/*.md`. Формули набрані MathML — працює офлайн, без інтернету.
> Посилання на конспекти окремих слайдів ведуть до `.md`-файлів у репозиторії.
> Перезбирання: `./kb/build.sh`
"""]
for anchor, path in ORDER:
    body = open(path, encoding='utf-8').read()
    # прибрати перший заголовок H1 — замінимо власним із якорем
    m = re.match(r'#\s+(.+?)\n', body)
    title = m.group(1) if m else os.path.basename(path)
    if m: body = body[m.end():]
    out.append(f'\n\n# {title} {{#{anchor}}}\n\n' + fix_links(body))
print("\n".join(out))
