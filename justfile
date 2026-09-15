# Репозиторій курсу «Комп'ютерне моделювання дискретно-подійних систем»

_default:
    @just --list

# Відформатувати і полагодити те, що виправляється автоматично
fmt:
    ruff format .
    ruff check --fix .

# Перевірити без змін (те саме робить CI, якщо з'явиться)
lint:
    ruff format --check --diff .
    ruff check .

# Перевірити типи (той самий тайпчекер, що в редакторі)
types:
    uvx ty check

# Перезібрати статичний HTML бази знань
kb:
    ./kb/build.sh

# Прокинути команду в практикум: just lab 01 all
lab NUM *ARGS:
    cd labs/{{ NUM }}-*/project && just {{ ARGS }}

# Синхронізувати спільний .venv після зміни залежностей будь-де
sync:
    uv sync --all-packages
