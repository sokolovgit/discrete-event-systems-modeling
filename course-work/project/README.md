# Код курсової

| Шлях | Що це |
|---|---|
| `analysis/` | Python-частина (`pyproject.toml` + `src/`) |
| `engine/` | рушій стохастичної мережі Петрі і модель конвеєра — Java 25, Maven (`pom.xml`) |
| `analysis/src/conveyor_net.py` | опис мережі розділу 2 → PNML для PetriObjModelPaint |
| `analysis/src/net_diagram.py` | рисунок мережі для записки (draw.io) |
| `analysis/src/conveyor_des.py` | незалежна пряма подієва модель (Python) для звірки рушія |
| `petriobj/` | запуск PetriObjModelPaint з командного рядка (`PetriRun.java`), окремий Eclipse-проєкт для jdtls |
| `analysis/src/check_net.py` | мережа проти PetriObjModelPaint і подієвої моделі |
| `out/` | результати прогонів |

Команди — у `justfile` (`just build`, `just test`, `just run …`, `just check-net`).
Maven ставиться з `~/dotfiles/Brewfile`; Python-залежності (`analysis/pyproject.toml`) — у спільному uv workspace репозиторію.

Далі тут з'являться код експериментального дослідження (буфери ємності 1, оптимізація
розміщення 10 буферів між 5 пристроями, вплив кількості пристроїв), обробка результатів і
графіки.

⚠️ У тексті записки має бути **посилання на репозиторій з кодом** — вимога посібника (с. 8);
цей репозиторій приватний, див. `../TODO.md`.
