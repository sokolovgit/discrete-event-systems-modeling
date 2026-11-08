# Код курсової

| Шлях | Що це |
|---|---|
| `engine/` | рушій стохастичної мережі Петрі з багатоканальними переходами — пакет `spn`, лише стандартна бібліотека; про конвеєр нічого не знає |
| `model/` | модель конвеєра на рушії — пакет `conveyor`: мережа розділу 2, параметри, статистика прогону за формулами 2.3 |
| `utils/` | утиліти моделювання й записки: пакет `petrinet` — `layout` (координати мережі й PNML для PetriObjModelPaint, `just pnml` → `utils/out/`), `diagram` (рисунок 2.1, `just net-figure`); пакет `report` — `latex` (таблиці для записки), `paths` (шляхи) |
| `analysis/` | пакет `verification`: `des` — незалежна подієва модель, `petriobj` — звірка з PetriObjModelPaint (`just check-net`), `verify` — прогони й перевірки верифікації, `publish` — таблиці, графіки й протокол для записки (`just verify`); пакет `experiments` — розділ 4 (`just experiments`, етапи кешуються в CSV, `--fresh` — перерахувати); згодом пакет `experiments`; результати в CSV — `results/` |
| `petriobj/` | запуск PetriObjModelPaint з командного рядка (`PetriRun.java`), окремий Eclipse-проєкт для jdtls |

Залежності йдуть в один бік: `engine` ← `model` ← `utils` ← `analysis`. Кожна частина — учасник
спільного uv workspace репозиторію (`just sync` у корені).

Команди — у `justfile` (`just test`, `just run`, `just trace`, `just verify`, `just experiments`, `just check-net`, `just net-figure`, `just uml`, `just listings`, `just pnml`).

⚠️ У тексті записки має бути **посилання на репозиторій з кодом** — вимога посібника (с. 8);
цей репозиторій приватний, див. `../TODO.md`.
