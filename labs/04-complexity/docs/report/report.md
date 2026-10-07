---
discipline: Комп'ютерне моделювання дискретно-подійних систем
work: Комп'ютерний практикум № 4
topic: Оцінка точності та складності алгоритму імітації
author: Соколов О. В.
course: IV
group: ІП-33
teacher: Коринецький Д. С.
department: Кафедра інформатики і програмної інженерії
year: 2026
logo: assets/kpi-logo.png
---

# Комп'ютерний практикум № 4

Мета практикуму – оцінити, як час роботи алгоритму імітації залежить від складності
моделі. Об'єкт дослідження – універсальний алгоритм імітації мережі масового
обслуговування з попереднього практикуму. Складність моделі задається кількістю систем
масового обслуговування (СМО) N, а кількість подій у моделі – числом N + 1: по одній
події виходу вимоги на кожну СМО і подія надходження.

Складність оцінено двома способами: експериментально, за виміряним часом імітації, і
теоретично, підрахунком елементарних операцій алгоритму. Експеримент повторено для
мережі іншої структури. Реалізація виконана мовою Python, повний код наведено в додатку А.

# Постановка завдання

1. Розробити модель масового обслуговування, яка складається з N систем масового
   обслуговування. Число N є параметром моделі. Кількість подій в моделі оцінюється
   числом N + 1 (20 балів).
2. Виконати експериментальну оцінку складності алгоритму імітації мережі масового
   обслуговування: серію експериментів, у якій спостерігається збільшення часу
   обчислення алгоритму імітації при збільшенні кількості подій у моделі (40 балів).
3. Виконати теоретичну оцінку складності побудованого алгоритму імітації (30 балів).
4. Повторити експеримент при зміні структури мережі масового обслуговування (10 балів).

# Виконання

## Завдання 1. Модель з N СМО

Модель – послідовний ланцюжок з N однакових одноканальних СМО з необмеженою чергою
(рисунок 1, внизу). Вимоги надходять з інтервалом $\exp(1)$ у першу СМО, проходять усі
N СМО по черзі й залишають мережу. Час обслуговування в кожній СМО $\exp(0{,}5)$, тож
завантаження кожної СМО $\rho = 0{,}5$ і мережа стійка за будь-якого N. Модель
будується функцією від N, тобто N – її параметр.

Для завдання 4 використано другу структуру – паралельні гілки (рисунок 1, вгорі):
вимога з однаковою ймовірністю $1/N$ іде в одну з N таких самих СМО і після неї
залишає мережу.

```mermaid
%%{init: {'theme':'neutral', 'flowchart': {'rankSpacing': 30, 'nodeSpacing': 22, 'wrappingWidth': 400}}}%%
flowchart LR
    subgraph A ["Ланцюжок"]
        direction LR
        C1(["Надходження<br/>exp(1)"]) --> S1["СМО1<br/>exp(0,5)"] --> S2["СМО2"] --> SD["…"] --> SN["СМОN"] --> D1(["Вихід"])
    end
    subgraph B ["Паралельні гілки"]
        direction LR
        C2(["Надходження<br/>exp(1)"]) -- "1/N" --> P1["СМО1<br/>exp(0,5)"]
        C2 -- "1/N" --> P2["СМО2"]
        C2 -- "1/N" --> PN["СМОN"]
        P1 --> D2(["Вихід"])
        P2 --> D2
        PN --> D2
    end
```

Рисунок 1 – Дві структури мережі з N СМО

Точність моделі перевірено на ланцюжку з $N = 5$. Вхідний потік пуассонівський, а
вихідний потік СМО M/M/1 теж пуассонівський з тією самою інтенсивністю, тому кожна СМО
ланцюжка працює як окрема M/M/1, для якої завантаження і середня довжина черги дорівнюють

$$\rho = 0{,}5, \qquad L_q = \frac{\rho^2}{1-\rho} = 0{,}5.$$

Результати 30 прогонів по
$T = 10\,000$ наведено в таблиці 1: для всіх п'яти СМО аналітичні значення лежать у
95 % довірчих інтервалах.

Таблиця 1 – Ланцюжок з 5 СМО і аналітична система M/M/1 (30 прогонів, $T = 10\,000$)

| СМО | Завантаження (імітація) | Завантаження (теорія) | Середня черга (імітація) | Середня черга (теорія) |
| ------------- | -------------------------- | ------------------------- | -------------------- | ----------------- |
| СМО1 | 0,500 ± 0,003 | 0,5 | 0,505 ± 0,012 | 0,5 |
| СМО2 | 0,498 ± 0,002 | 0,5 | 0,500 ± 0,009 | 0,5 |
| СМО3 | 0,500 ± 0,003 | 0,5 | 0,504 ± 0,011 | 0,5 |
| СМО4 | 0,501 ± 0,002 | 0,5 | 0,502 ± 0,010 | 0,5 |
| СМО5 | 0,499 ± 0,002 | 0,5 | 0,498 ± 0,010 | 0,5 |

Кожна вимога породжує одну подію надходження і по одній події виходу з кожної з N
СМО, тобто N + 1 подію. За час $T$ надходить у середньому $T/1$ вимог, тому очікувана
кількість подій – (N + 1)·T = 60 000. Модель обробила 59 922 ± 219 подій, що
підтверджує оцінку кількості подій числом N + 1.

## Завдання 2. Експериментальна оцінка складності

Час імітації вимірювався для N від 1 до 200 при фіксованому часі моделювання
$T = 500$. Вимірювався лише виклик імітації, без побудови моделі. Кожен прогін
повторювався тричі з однаковим початковим значенням генератора, і бралося мінімальне
значення часу, щоб відсікти випадкові затримки операційної системи. Результати наведено
в таблиці 2 і на рисунку 2.

Таблиця 2 – Час імітації ланцюжка з N СМО ($T = 500$)

| N | Кількість подій у моделі N + 1 | Оброблено подій | Час імітації, с | Час на одну подію, мкс |
| ------------ | ---------------------- | ------------------------- | --------------------- | ------------------- |
| 1 | 2 | 1025 | 0,003 | 3,4 |
| 5 | 6 | 2868 | 0,017 | 5,8 |
| 10 | 11 | 5365 | 0,046 | 8,5 |
| 20 | 21 | 10 282 | 0,139 | 13,5 |
| 40 | 41 | 20 784 | 0,493 | 23,7 |
| 60 | 61 | 27 955 | 0,949 | 33,9 |
| 80 | 81 | 41 296 | 1,829 | 44,3 |
| 100 | 101 | 45 318 | 2,481 | 54,8 |
| 125 | 126 | 58 699 | 3,993 | 68,0 |
| 150 | 151 | 70 162 | 5,712 | 81,4 |
| 175 | 176 | 72 980 | 6,981 | 95,7 |
| 200 | 201 | 85 396 | 9,291 | 108,8 |

![Час імітації ланцюжка](assets/01_chain_time.png)

Рисунок 2 – Час імітації та кількість оброблених подій для ланцюжка з N СМО

Час імітації зростає швидше за лінійну функцію: при збільшенні N з 100 до 200 він
зростає з 2,5 до 9,3 с, тобто в 3,7 раза. Апроксимація степеневою функцією за точками
$N \ge 20$ дає

$$t \approx 4{,}8 \cdot 10^{-4}\,(N+1)^{1{,}86}\ \text{с}.$$

Причину видно з двох останніх стовпців таблиці 2: зі зростанням N лінійно зростають і
кількість оброблених подій, і час обробки однієї події, а їхній добуток дає залежність,
близьку до квадратичної. Показник степеня 1,86 менший за 2, бо при великих N ланцюжок не
встигає заповнитися: вимога проходить кожну СМО в середньому за одну одиницю часу,
тобто весь ланцюжок – приблизно за N одиниць. Вимоги, що надійшли в останні N одиниць
прогону, не доходять до кінця ланцюжка, тому при $N = 200$ оброблено 85 396 подій
замість очікуваних 201 · 500 = 100 500.

## Завдання 3. Теоретична оцінка складності

Складність алгоритму імітації оцінюється формулою

$$O(v \cdot timeMod \cdot k),$$

де $v$ – інтенсивність подій, $timeMod$ – час моделювання, $k$ – середня кількість
елементарних операцій на обробку однієї події. Добуток v·timeMod – це кількість
подій за прогін.

Кількість операцій $k$ визначається циклом імітації. На кожному кроці алгоритм проходить
усі $N + 2$ елементи моделі (джерело, N СМО і вихід) кілька разів. Під елементарною
операцією розуміємо одне звернення до елемента. Кроки циклу і кількість операцій на
кожному наведено в таблиці 3. Обробка самої події – звільнення каналу, взяття вимоги з
черги, генерування часу обслуговування, передача вимоги далі – від N не залежить і
дає сталу кількість операцій.

Таблиця 3 – Кількість операцій на один крок циклу імітації

| Крок циклу | Операцій |
| ------------------------------------------------------------------- | --------------------------------- |
| пошук найближчого моменту події $\min t_{next}$ | $N + 2$ |
| накопичення статистики всіх елементів | $N + 2$ |
| підрахунок вимог у мережі | $N$ |
| просування часу всіх елементів | $N + 2$ |
| пошук елементів з подією в поточний момент: знайти подію і переконатися, що інших немає | $2(N + 2)$ |
| обробка події | стала |

Разом на одну подію

$$k = 5(N + 2) + N = 6N + 10 = O(N).$$

Інтенсивність подій залежить від структури мережі. У ланцюжку кожна вимога породжує
$N + 1$ подію, тож

$$v = \frac{N+1}{\bar t_{надх}},$$

$$O\big(v \cdot timeMod \cdot k\big) = O\big((N+1) \cdot timeMod \cdot (6N + 10)\big) = O(N^2 \cdot timeMod).$$

У паралельній структурі вимога породжує дві події незалежно від N, тож

$$v = \frac{2}{\bar t_{надх}},$$

$$O\big(v \cdot timeMod \cdot k\big) = O\big(2 \cdot timeMod \cdot (6N + 10)\big) = O(N \cdot timeMod).$$

Для перевірки теоретичну кількість операцій порівняно з виміряним часом (рисунок 3).
Якщо теорія правильна, час має бути пропорційний кількості операцій:

$$W = E \cdot k(N), \qquad t = a \cdot W,$$

де $E$ – фактична кількість оброблених подій, $a$ – час однієї операції. За методом найменших квадратів отримано $a \approx 90$ нс для ланцюжка і
$a \approx 87$ нс для паралельних гілок. Коефіцієнт детермінації – 1,000 і 0,998
відповідно, тобто теоретична оцінка пояснює виміряний час практично повністю, а час однієї
операції для обох структур однаковий. Помітне відхилення є лише при $N \le 10$: там
переважає стала частина обробки події, яку формула для $k$ не враховує.

![Теорія і вимірювання](assets/03_theory_vs_measured.png)

Рисунок 3 – Виміряний час імітації і теоретична кількість операцій

Отже, домінантна частина роботи алгоритму – послідовні проходи по всіх елементах на
кожному кроці. Її можна зменшити, якщо зберігати моменти подій у черзі з пріоритетом
(бінарній купі): тоді пошук найближчої події коштує $O(\log N)$ замість $O(N)$. Але й
статистику тоді треба накопичувати лише для елементів, стан яких змінився, інакше прохід
по всіх елементах залишиться.

## Завдання 4. Експеримент для іншої структури мережі

Експеримент повторено для паралельних гілок з тими самими параметрами. Результати
наведено в таблиці 4 і на рисунку 4.

Таблиця 4 – Час імітації паралельних гілок з N СМО ($T = 500$)

| N | Кількість подій у моделі N + 1 | Оброблено подій | Час імітації, с | Час на одну подію, мкс |
| ------------ | ----------------------- | ------------------------ | ---------------------- | ------------------- |
| 1 | 2 | 1010 | 0,004 | 3,8 |
| 5 | 6 | 974 | 0,006 | 5,9 |
| 10 | 11 | 974 | 0,008 | 8,3 |
| 20 | 21 | 974 | 0,013 | 13,2 |
| 40 | 41 | 971 | 0,022 | 23,0 |
| 60 | 61 | 974 | 0,032 | 33,1 |
| 80 | 81 | 974 | 0,042 | 43,6 |
| 100 | 101 | 974 | 0,053 | 54,3 |
| 125 | 126 | 974 | 0,065 | 66,7 |
| 150 | 151 | 974 | 0,077 | 79,5 |
| 175 | 176 | 974 | 0,090 | 92,1 |
| 200 | 201 | 974 | 0,102 | 104,3 |

![Порівняння структур](assets/02_structures.png)

Рисунок 4 – Час імітації і час на одну подію для двох структур мережі

У паралельній структурі кількість оброблених подій від N не залежить – близько 974 за
прогін, що відповідає двом подіям на кожну з приблизно 490 вимог. Час імітації зростає
лінійно: апроксимація дає

$$t \approx 7{,}4 \cdot 10^{-4}\,(N+1)^{0{,}93}\ \text{с},$$

що відповідає теоретичній оцінці O(N·timeMod). При $N = 200$ паралельна мережа
імітується за 0,10 с проти 9,3 с для ланцюжка.

Водночас час обробки однієї події для обох структур практично однаковий і лінійно
зростає з N (рисунок 4, праворуч): ціна події визначається кількістю елементів моделі, а
не її структурою. Структура впливає лише на інтенсивність подій $v$: у ланцюжку вона
пропорційна N, у паралельних гілках стала. Саме цим пояснюється різниця в порядку
складності – $O(N^2)$ проти $O(N)$.

# Висновок

У роботі побудовано модель мережі масового обслуговування з N СМО, де N – параметр
моделі, і досліджено складність універсального алгоритму імітації. Точність моделі
підтверджено для ланцюжка з п'яти СМО: завантаження і довжини черг збігаються з
аналітичною системою M/M/1, а кількість оброблених подій – з оцінкою (N+1)·T.

Експериментально встановлено, що час імітації ланцюжка зростає як (N+1)^1,86^ – від
0,05 с при $N = 10$ до 9,3 с при $N = 200$. Теоретична оцінка за формулою
O(v·timeMod·k) дає k = 6N + 10 операцій на подію і складність
O(N²·timeMod) для ланцюжка. Теоретична кількість операцій пояснює виміряний
час з коефіцієнтом детермінації 1,000, одна операція триває близько 90 нс. Показник
1,86 замість 2 пояснюється тим, що за обраний час моделювання довгий ланцюжок не встигає
заповнитися.

Для паралельної структури мережі час імітації зростає лінійно, як (N+1)^0,93^, що
відповідає оцінці O(N·timeMod). Час обробки однієї події для обох структур
однаковий, тож порядок складності алгоритму визначається тим, як структура мережі
впливає на інтенсивність подій.

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# Додаток А. Програмний код

## А.1. Модуль funrand.py

Генератори часових затримок.

```python
"""Генератори часових затримок."""

import math

import numpy as np

_rng = np.random.default_rng(0)


def seed(value: int) -> None:
    global _rng
    _rng = np.random.default_rng(value)


def _uniform01() -> float:
    # Нуль відкидаємо, бо ln 0 = -inf.
    a = 0.0
    while a == 0.0:
        a = _rng.random()
    return a


def exp(mean: float) -> float:
    return -mean * math.log(_uniform01())


def unif(low: float, high: float) -> float:
    return low + _uniform01() * (high - low)


def norm(mean: float, dev: float) -> float:
    return mean + dev * _rng.standard_normal()


def erlang(mean: float, k: int) -> float:
    return -mean / k * sum(math.log(_uniform01()) for _ in range(k))


def choice(values: list, probs: list[float]):
    u = _uniform01()
    acc = 0.0
    for value, p in zip(values, probs, strict=True):
        acc += p
        if u <= acc:
            return value
    return values[-1]
```

## А.2. Модуль elements.py

Елементи мережі масового обслуговування: Job, Create, Process, Dispose.

```python
"""Елементи мережі масового обслуговування: Job, Create, Process, Dispose."""

import math
from collections import Counter, deque
from collections.abc import Callable
from dataclasses import dataclass

import funrand

INF = math.inf


@dataclass
class Job:
    t_enter: float
    type: int = 1
    origin: int = 1  # тип при надходженні


Delay = Callable[[Job], float]
Router = Callable[[Job], "Element | None"]


class Element:
    def __init__(self, name: str):
        self.name = name
        self.tnext = INF
        self.tcurr = 0.0
        self.quantity = 0
        self.router: Router = lambda job: None
        self.routed = Counter()

    def set_next(self, element: "Element") -> None:
        self.router = lambda job: element

    def set_routes(self, routes: list[tuple["Element | None", float]]) -> None:
        # Залишок до 1 – вихід з мережі.
        targets = [e for e, _ in routes]
        probs = [p for _, p in routes]
        if sum(probs) > 1 + 1e-9:
            raise ValueError(f"{self.name}: сума ймовірностей {sum(probs)} > 1")
        if 1 - sum(probs) > 1e-12:
            targets.append(None)
            probs.append(1 - sum(probs))
        self.router = lambda job: funrand.choice(targets, probs)

    def set_priority(self, targets: list["Process"]) -> None:
        # Якщо всі заблоковані, вимога йде в першу і там отримує відмову.
        self.router = lambda job: next((t for t in targets if t.can_accept()), targets[0])

    def pass_on(self, job: Job) -> None:
        nxt = self.router(job)
        self.routed[nxt.name if nxt else "вихід"] += 1
        if nxt is not None:
            nxt.in_act(job)

    def in_act(self, job: Job) -> None:
        pass

    def out_act(self) -> None:
        self.quantity += 1

    def do_statistics(self, delta: float) -> None:
        pass

    def result(self, time: float) -> dict:
        return {"name": self.name, "quantity": self.quantity}


class Create(Element):
    def __init__(
        self,
        name: str,
        delay: Delay,
        *,
        first: float = 0.0,
        new_job: Callable[[float], Job] = Job,
    ):
        super().__init__(name)
        self.delay = delay
        self.new_job = new_job
        self.tnext = first

    def out_act(self) -> None:
        super().out_act()
        job = self.new_job(self.tcurr)
        self.tnext = self.tcurr + self.delay(job)
        self.pass_on(job)


class Process(Element):
    def __init__(
        self,
        name: str,
        delay: Delay,
        *,
        channels: int | None = 1,
        max_queue: float = INF,
        lifo: bool = False,
        priority: Callable[[Job], float] | None = None,
    ):
        super().__init__(name)
        self.delay = delay
        self.channels = channels
        self.max_queue = max_queue
        self.lifo = lifo
        self.priority = priority
        n = channels or 0
        self.busy_until: list[float] = [INF] * n
        self.jobs: list[Job | None] = [None] * n
        self.queue: deque[Job] = deque()
        self.arrivals = 0
        self.failure = 0
        self.mean_queue = 0.0
        self.busy_time = 0.0
        self.last_arrival: float | None = None
        self.interarrival_sum = 0.0

    @property
    def state(self) -> int:
        return sum(job is not None for job in self.jobs)

    def can_accept(self) -> bool:
        return (
            self.channels is None or self.state < self.channels or len(self.queue) < self.max_queue
        )

    def _start(self, job: Job) -> None:
        free = next((i for i, j in enumerate(self.jobs) if j is None), None)
        if free is None:
            self.jobs.append(None)
            self.busy_until.append(INF)
            free = len(self.jobs) - 1
        self.jobs[free] = job
        self.busy_until[free] = self.tcurr + self.delay(job)

    def _take(self) -> Job:
        key = self.priority
        if key is not None:
            best = min(range(len(self.queue)), key=lambda i: key(self.queue[i]))
            job = self.queue[best]
            del self.queue[best]
            return job
        return self.queue.pop() if self.lifo else self.queue.popleft()

    def _refresh(self) -> None:
        self.tnext = min(self.busy_until, default=INF)

    def preload(self, busy: list[tuple[Job, float]], queue: list[Job]) -> None:
        for i, (job, t_end) in enumerate(busy):
            self.jobs[i] = job
            self.busy_until[i] = t_end
        self.queue.extend(queue)
        self._refresh()

    def in_act(self, job: Job) -> None:
        self.arrivals += 1
        if self.last_arrival is not None:
            self.interarrival_sum += self.tcurr - self.last_arrival
        self.last_arrival = self.tcurr
        if self.channels is None or self.state < self.channels:
            self._start(job)
        elif len(self.queue) < self.max_queue:
            self.queue.append(job)
        else:
            self.failure += 1
        self._refresh()

    def out_act(self) -> None:
        done = []
        for i, t in enumerate(self.busy_until):
            if t == self.tcurr:
                super().out_act()
                job = self.jobs[i]
                assert job is not None
                done.append(job)
                self.jobs[i] = None
                self.busy_until[i] = INF
                if self.queue:
                    self._start(self._take())
        self._refresh()
        # Далі – лише після звільнення каналів: маршрут може вести назад у цю ж СМО.
        for job in done:
            self.pass_on(job)

    def do_statistics(self, delta: float) -> None:
        self.mean_queue += len(self.queue) * delta
        self.busy_time += self.state * delta

    def result(self, time: float) -> dict:
        intervals = self.arrivals - 1
        return {
            "name": self.name,
            "arrivals": self.arrivals,
            "served": self.quantity,
            "failure": self.failure,
            "p_failure": self.failure / self.arrivals if self.arrivals else 0.0,
            "mean_queue": self.mean_queue / time,
            "mean_load": self.busy_time / time,
            "mean_interarrival": self.interarrival_sum / intervals if intervals > 0 else 0.0,
            "routed": dict(self.routed),
        }


class Dispose(Element):
    def __init__(self, name: str):
        super().__init__(name)
        self.times: dict[int, list[float]] = {}
        self.exits: list[float] = []

    def in_act(self, job: Job) -> None:
        self.quantity += 1
        self.times.setdefault(job.origin, []).append(self.tcurr - job.t_enter)
        self.exits.append(self.tcurr)

    def result(self, time: float) -> dict:
        all_times = [t for ts in self.times.values() for t in ts]
        gaps = len(self.exits) - 1
        return {
            "name": self.name,
            "quantity": self.quantity,
            "mean_time": sum(all_times) / len(all_times) if all_times else 0.0,
            "mean_time_by_type": {k: sum(v) / len(v) for k, v in sorted(self.times.items())},
            "mean_exit_interval": (self.exits[-1] - self.exits[0]) / gaps if gaps > 0 else 0.0,
        }
```

## А.3. Модуль model.py

Цикл імітації за принципом найближчої події.

```python
"""Цикл імітації за принципом найближчої події."""

from collections import Counter
from collections.abc import Callable

from elements import INF, Create, Element, Process


class Model:
    def __init__(
        self,
        elements: list[Element],
        on_event: Callable[["Model"], None] | None = None,
    ):
        self.elements = elements
        self.on_event = on_event
        self.processes = [e for e in elements if isinstance(e, Process)]
        self.tcurr = 0.0
        self.mean_in_system = 0.0
        self.counters = Counter()
        self.events = 0

    def simulate(self, time: float) -> dict:
        tcurr = 0.0
        for e in self.elements:
            e.tcurr = tcurr
        while tcurr < time:
            tnext = min(e.tnext for e in self.elements)
            if tnext == INF:
                break
            tnext = min(tnext, time)
            # Статистика за інтервал – ДО просування часу, інакше delta = 0.
            for e in self.elements:
                e.do_statistics(tnext - tcurr)
            self.mean_in_system += self._in_system() * (tnext - tcurr)
            tcurr = self.tcurr = tnext
            for e in self.elements:
                e.tcurr = tcurr
            while event := next((e for e in self.elements if e.tnext == tcurr), None):
                event.out_act()
                self.events += 1
            if self.on_event:
                self.on_event(self)
        self.tcurr = tcurr
        return self.results()

    def _in_system(self) -> int:
        return sum(len(p.queue) + p.state for p in self.processes)

    def results(self) -> dict:
        t = self.tcurr
        return {
            "time": t,
            "created": sum(e.quantity for e in self.elements if isinstance(e, Create)),
            "failed": sum(p.failure for p in self.processes),
            "mean_in_system": self.mean_in_system / t,
            "counters": dict(self.counters),
            "events": self.events,
            "elements": {e.name: e.result(t) for e in self.elements},
        }
```

## А.4. Модуль experiment.py

Повторні прогони моделі, довірчі інтервали, спільний стиль графіків.

```python
"""Повторні прогони моделі, довірчі інтервали, спільний стиль графіків."""

import json
from collections.abc import Callable
from pathlib import Path
from typing import TypedDict

import funrand
import matplotlib.pyplot as plt
import numpy as np
from model import Model
from scipy import stats

OUT = Path(__file__).resolve().parent.parent / "out"
OUT.mkdir(exist_ok=True)


class Estimate(TypedDict):
    mean: float
    half: float


plt.rcParams.update(
    {
        "figure.dpi": 130,
        "axes.grid": True,
        "grid.alpha": 0.3,
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)


def run(build: Callable[[], Model], time: float, seed: int) -> dict:
    funrand.seed(seed)
    return build().simulate(time)


def replicate(
    build: Callable[[], Model], time: float, n: int = 30, base_seed: int = 1
) -> list[dict]:
    return [run(build, time, base_seed + i) for i in range(n)]


def summary(values: list[float], confidence: float = 0.95) -> Estimate:
    x = np.asarray(values, dtype=float)
    half = stats.t.ppf((1 + confidence) / 2, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
    return {"mean": float(x.mean()), "half": float(half)}


def metric(runs: list[dict], element: str, key: str) -> Estimate:
    return summary([r["elements"][element][key] for r in runs])


def fmt(e: Estimate, digits: int = 3) -> str:
    return f"{e['mean']:.{digits}f} ± {e['half']:.{digits}f}"


def save_json(name: str, data: dict) -> None:
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def save_fig(fig, name: str) -> None:
    fig.tight_layout()
    fig.savefig(OUT / name, bbox_inches="tight")
    plt.close(fig)
```

## А.5. Модуль networks.py

Мережі з N СМО: послідовний ланцюжок і паралельні гілки.

```python
"""Мережі з N СМО: послідовний ланцюжок і паралельні гілки."""

import funrand
from elements import Create, Dispose, Process
from model import Model

ARRIVAL = 1.0
SERVICE = 0.5


def chain(n: int) -> Model:
    arrivals = Create("Надходження", lambda job: funrand.exp(ARRIVAL))
    stations = [Process(f"СМО{i}", lambda job: funrand.exp(SERVICE)) for i in range(1, n + 1)]
    out = Dispose("Вихід")
    arrivals.set_next(stations[0])
    for current, following in zip(stations, [*stations[1:], out], strict=True):
        current.set_next(following)
    return Model([arrivals, *stations, out])


def parallel(n: int) -> Model:
    arrivals = Create("Надходження", lambda job: funrand.exp(ARRIVAL))
    stations = [Process(f"СМО{i}", lambda job: funrand.exp(SERVICE)) for i in range(1, n + 1)]
    out = Dispose("Вихід")
    arrivals.set_routes([(s, 1 / n) for s in stations])
    for s in stations:
        s.set_next(out)
    return Model([arrivals, *stations, out])
```

## А.6. Модуль complexity.py

Вимірювання часу імітації і теоретична кількість операцій.

```python
"""Вимірювання часу імітації і теоретична кількість операцій."""

import time
from collections.abc import Callable
from typing import TypedDict

import funrand
import numpy as np
from model import Model

NS = [1, 5, 10, 20, 40, 60, 80, 100, 125, 150, 175, 200]
TIME = 500.0
REPEATS = 3


class Point(TypedDict):
    n: int
    events: int
    seconds: float
    us_per_event: float


def measure(build: Callable[[int], Model], ns: list[int] = NS) -> list[Point]:
    points: list[Point] = []
    for n in ns:
        best, events = float("inf"), 0
        # Мінімум із повторів відсікає випадкові затримки операційної системи.
        for _ in range(REPEATS):
            funrand.seed(1)
            model = build(n)
            start = time.perf_counter()
            events = model.simulate(TIME)["events"]
            best = min(best, time.perf_counter() - start)
        per_event = best / events * 1e6
        points.append({"n": n, "events": events, "seconds": best, "us_per_event": per_event})
        print(f"  N = {n:3}: подій {events:6}, час {best:7.3f} с, {per_event:6.1f} мкс/подію")
    return points


def operations_per_event(n: int) -> int:
    # По одному зверненню до кожного з n + 2 елементів у п'яти проходах циклу
    # Model.simulate і до кожної СМО при підрахунку вимог у мережі.
    elements = n + 2
    return 5 * elements + n


def power_fit(x: list[float], y: list[float]) -> tuple[float, float]:
    p, log_c = np.polyfit(np.log(x), np.log(y), 1)
    return float(p), float(np.exp(log_c))
```

## А.7. Модуль task1.py

Завдання 1: модель з N СМО і перевірка її точності.

```python
"""Завдання 1: модель з N СМО і перевірка її точності."""

from experiment import fmt, metric, replicate, save_json, summary
from networks import ARRIVAL, SERVICE, chain

N = 5
TIME = 10_000.0


def main() -> None:
    # Ланцюжок M/M/1 з пуассонівським входом: кожна СМО – окрема M/M/1 (теорема Берка).
    rho = SERVICE / ARRIVAL
    theory = {"mean_load": rho, "mean_queue": rho**2 / (1 - rho)}
    runs = replicate(lambda: chain(N), TIME, n=30)

    rows = []
    print(f"Ланцюжок з N = {N} СМО, 30 прогонів по {TIME:.0f} од. часу:")
    for i in range(1, N + 1):
        load = metric(runs, f"СМО{i}", "mean_load")
        queue = metric(runs, f"СМО{i}", "mean_queue")
        rows.append({"name": f"СМО{i}", "load": load, "queue": queue})
        print(
            f"  СМО{i}: завантаження {fmt(load)} (теорія {theory['mean_load']}),"
            f" черга {fmt(queue)} (теорія {theory['mean_queue']})"
        )

    events = summary([r["events"] for r in runs])
    expected = (N + 1) * TIME / ARRIVAL
    print(f"  подій за прогон: {fmt(events, 0)}, очікувано (N + 1) · T / t_надх = {expected:.0f}")
    save_json(
        "task1.json",
        {
            "n": N,
            "time": TIME,
            "theory": theory,
            "rows": rows,
            "events": events,
            "events_expected": expected,
        },
    )


if __name__ == "__main__":
    main()
```

## А.8. Модуль task2.py

Завдання 2: експериментальна оцінка складності для ланцюжка з N СМО.

```python
"""Завдання 2: експериментальна оцінка складності для ланцюжка з N СМО."""

import matplotlib.pyplot as plt
from complexity import TIME, measure, power_fit
from experiment import save_fig, save_json
from networks import chain


def main() -> None:
    print(f"Ланцюжок, час моделювання {TIME:.0f}:")
    points = measure(chain)
    tail = [p for p in points if p["n"] >= 20]
    p, c = power_fit([q["n"] + 1 for q in tail], [q["seconds"] for q in tail])
    print(f"  апроксимація t ≈ {c:.2e} · (N + 1)^{p:.2f}")
    save_json("task2.json", {"time": TIME, "points": points, "fit": {"power": p, "coef": c}})

    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    x = [q["n"] + 1 for q in points]
    ax[0].plot(x, [q["seconds"] for q in points], "o-", label="вимірювання")
    ax[0].plot(x, [c * v**p for v in x], "--", label=f"$c\\,(N+1)^{{{p:.2f}}}$")
    ax[0].set_xlabel("кількість подій у моделі, N + 1")
    ax[0].set_ylabel("час імітації, с")
    ax[0].legend()
    ax[1].plot(x, [q["events"] for q in points], "o-", color="#54a24b")
    ax[1].set_xlabel("кількість подій у моделі, N + 1")
    ax[1].set_ylabel("оброблено подій за прогон")
    save_fig(fig, "01_chain_time.png")


if __name__ == "__main__":
    main()
```

## А.9. Модуль task3.py

Завдання 3: теоретична оцінка складності O(v · timeMod · k) і порівняння з вимірюванням.

```python
"""Завдання 3: теоретична оцінка складності O(v · timeMod · k) і порівняння з вимірюванням."""

import json

import matplotlib.pyplot as plt
import numpy as np
from complexity import TIME, operations_per_event
from experiment import OUT, save_fig, save_json
from networks import ARRIVAL


def expected_events(structure: str, n: int) -> float:
    per_job = n + 1 if structure == "chain" else 2
    return per_job * TIME / ARRIVAL


def main() -> None:
    result = {}
    fig, ax = plt.subplots(figsize=(7, 3.8))
    for structure, label in (("chain", "ланцюжок"), ("parallel", "паралельні гілки")):
        name = "task2.json" if structure == "chain" else "task4.json"
        points = json.loads((OUT / name).read_text(encoding="utf-8"))["points"]
        # Фактична кількість подій: на початку прогону ланцюжок ще не заповнений.
        ops = [q["events"] * operations_per_event(q["n"]) for q in points]
        expected = [expected_events(structure, q["n"]) for q in points]
        seconds = [q["seconds"] for q in points]
        a = float(np.dot(ops, seconds) / np.dot(ops, ops))
        r2 = 1 - np.sum((np.array(seconds) - a * np.array(ops)) ** 2) / np.sum(
            (np.array(seconds) - np.mean(seconds)) ** 2
        )
        result[structure] = {
            "ns_per_op": a * 1e9,
            "r2": float(r2),
            "ops": ops,
            "expected_events": expected,
        }
        print(f"{label}: {a * 1e9:.0f} нс на операцію, R² = {r2:.4f}")
        ax.plot(ops, seconds, "o", label=f"{label}, $R^2$ = {r2:.3f}")
        ax.plot(ops, [a * w for w in ops], "--", color="0.5")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("теоретична кількість операцій $v \\cdot timeMod \\cdot k$")
    ax.set_ylabel("виміряний час, с")
    ax.legend()
    save_fig(fig, "03_theory_vs_measured.png")
    save_json("task3.json", result)


if __name__ == "__main__":
    main()
```

## А.10. Модуль task4.py

Завдання 4: той самий експеримент для паралельних гілок з N СМО.

```python
"""Завдання 4: той самий експеримент для паралельних гілок з N СМО."""

import json

import matplotlib.pyplot as plt
from complexity import TIME, measure, power_fit
from experiment import OUT, save_fig, save_json
from networks import parallel


def main() -> None:
    print(f"Паралельні гілки, час моделювання {TIME:.0f}:")
    points = measure(parallel)
    tail = [p for p in points if p["n"] >= 20]
    p, c = power_fit([q["n"] + 1 for q in tail], [q["seconds"] for q in tail])
    print(f"  апроксимація t ≈ {c:.2e} · (N + 1)^{p:.2f}")
    save_json("task4.json", {"time": TIME, "points": points, "fit": {"power": p, "coef": c}})

    chain_points = json.loads((OUT / "task2.json").read_text(encoding="utf-8"))["points"]
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    for data, label in ((chain_points, "ланцюжок"), (points, "паралельні гілки")):
        x = [q["n"] + 1 for q in data]
        ax[0].plot(x, [q["seconds"] for q in data], "o-", label=label)
        ax[1].plot(x, [q["us_per_event"] for q in data], "o-", label=label)
    ax[0].set_yscale("log")
    ax[0].set_ylabel("час імітації, с")
    ax[1].set_ylabel("час на одну подію, мкс")
    for a in ax:
        a.set_xlabel("кількість подій у моделі, N + 1")
        a.legend()
    save_fig(fig, "02_structures.png")


if __name__ == "__main__":
    main()
```
