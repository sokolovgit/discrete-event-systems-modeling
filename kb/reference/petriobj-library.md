# Бібліотека класів Петрі-об'єктного моделювання (`PetriObj` package)

Джерело: Лекція 12 «Формалізм Петрі-об'єктної моделі», слайд 17
(`docs/10 Тема 2.1 .../Лекція 12 Формалізм Петрі-обєктної моделі.pdf#page=17`)

Це API, з яким виконується **комп'ютерний практикум 7**.

## `PetriObjModel` — модель загалом

| Член | Сигнатура |
|---|---|
| поле | `listObj: ArrayList<PetriSim>` |
| поле | `t: double` |
| метод | `go(double time)` |
| метод | `sortObj(ArrayList<PetriSim> listObj): ArrayList<PetriSim>` |
| метод | `getListObj(): ArrayList<PetriSim>` |
| метод | `setListObj(ArrayList<PetriSim> listObj)` |

## `PetriSim` — Петрі-імітатор (базовий клас об'єкта)

| Член | Сигнатура |
|---|---|
| поле | `net: PetriNet` |
| поле | `timeModeling: double` |
| метод | `doT()` |
| метод | `input()` |
| метод | `output()` |
| метод | `doStatistica()` |

## `PetriNet` — мережа Петрі

| Член | Сигнатура |
|---|---|
| поле | `name: String` |
| поле | `ListP: PetriP[]` |
| поле | `listT: PetriT[]` |
| поле | `listIn: ArcIn[]` |
| поле | `listOut: ArcOut[]` |
| метод | `getListP(): PetriP[]` |
| метод | `getListT(): PetriT[]` |

## `PetriP` — позиція

| Член | Сигнатура |
|---|---|
| поле | `name: String`, `number: int`, `mark: Integer`, `mean: double` |
| метод | `decreaseMark(int a)` |
| метод | `increaseMark(int a)` |
| метод | `setMark(int a)` |
| метод | `getMark()` |

`mark` — поточна кількість маркерів ($M_P$); `mean` — накопичене середнє
(для статистики: середня довжина черги тощо).

## `PetriT` — перехід

| Поле | Тип | Зміст |
|---|---|---|
| `name` | `String` | ім'я |
| `number` | `int` | номер |
| `buffer` | `Integer` | скільки маркерів «усередині» переходу |
| `timeServ` | `double` | час обслуговування ($R_T$) |
| `priority` | `int` | пріоритет $c_T$ |
| `probability` | `double` | ймовірність запуску $b_T$ |
| `minTime` | `double` | найближчий момент події ($\tau_T$) |
| `distribution` | `String` | закон розподілу затримки |
| `parametr` | `double` | параметр розподілу |
| `timeOut` | `ArrayList<Double>` | список запланованих подій ($E_T$) |
| `inP` | `ArrayList<Integer>` | вхідні позиції |
| `inPwithInf` | `ArrayList<Integer>` | вхідні позиції з інформаційними дугами |
| `outP` | `ArrayList<Integer>` | вихідні позиції |

| Метод | Призначення |
|---|---|
| `setDistribution(String s, double parametr)` | задати закон розподілу затримки |
| `generateTimeserv(): double` | згенерувати випадкову затримку |
| `getMinTime()` | $\tau_T$ |
| `creatInP(Petri_P[] pp, TiesIn[] ties)` | побудувати вхідні дуги |
| `creatOutP(Petri_P[] pp, TiesOut[] ties)` | побудувати вихідні дуги |
| `condition(PetriP[] pp): boolean` | предикат $Z(T,t)$ — умова запуску |
| `input(double currentTime)` | $D^{-}$ для цього переходу |
| `output(double currentTime)` | $D^{+}$ для цього переходу |
| `minEvent()` | визначити найближчу подію |

**Відповідність теорії:** `timeOut` — це $E_T(t)$ з Лекції 11;
`condition()` — предикат $Z$; `buffer` — кількість активних каналів $v_T$.

## `ArcIn` — вхідна дуга (позиція → перехід)

| Член | Сигнатура |
|---|---|
| поле | `numP: Integer`, `numT: Integer`, `k: Integer`, `inf: boolean` |
| метод | `getNumP()`, `getNumT()`, `setInf(boolean s)`, `getIsInf()` |

`k` — кратність дуги ($W_{P,T}$). **`inf: boolean` — ознака інформаційної дуги**:
якщо `true`, маркери перевіряються, але **не вилучаються** (множина $P^{\circ}$
з Лекції 11).

## `ArcOut` — вихідна дуга (перехід → позиція)

| Член | Сигнатура |
|---|---|
| поле | `numP: Integer`, `numT: Integer`, `k: Integer` |
| метод | `getNumP()`, `getNumT()`, `getQuantity()` |

## `FunRand` — генератори випадкових чисел

| Метод | Розподіл |
|---|---|
| `exp(double t)` | експоненційний із середнім `t` |
| `unif(double a, double b)` | рівномірний на $[a; b]$ |
| `norm(double a, double s)` | нормальний із середнім `a`, СКВ `s` |

Використовується в `PetriT.generateTimeserv()`. Зв'язок із Темою 1.2
(генератори випадкових чисел) та практикумом 1.

## `NetLibrary` — готові мережі

| Метод |
|---|
| `createNetStudent()` |
| `createNetDiscipline()` |
| `createNetDeansOffice()` |

Фабричні методи, що будують типові мережі — приклади з моделі навчального процесу
(та сама предметна область, що й «нечитабельна» мережа на слайді 6 Лекції 12).

## Порядок побудови моделі

1. Створити масиви `PetriP[]` та `PetriT[]`.
2. Задати дуги через `ArcIn[]` / `ArcOut[]` (або `creatInP` / `creatOutP`).
3. Зібрати `PetriNet`.
4. Успадкувати від `PetriSim`, перевизначити `doT()` за потреби.
5. Додати об'єкти у `PetriObjModel.listObj`.
6. Викликати `PetriObjModel.go(timeModeling)`.

---

## Джерело бібліотеки

**GitHub: <https://github.com/StetsenkoInna/PetriObjModelPaint>**

(вказано на слайді 3 Лекції 15 «ПЗ Петрі-об'єктного моделювання»)

Проєкт містить Javadoc: `dist/javadoc/PetriObj/PetriSim.html`.

## `PetriSim` за Javadoc (фактичні сигнатури)

| Тип | Метод і опис |
|---|---|
| `PetriSim` | `clone()` |
| `PetriT` | `doConflikt(java.util.ArrayList<PetriT> transitions)` — *solves conflict between transitions given in parametr transitions* |
| `void` | `doStatistics()` — *calculates mean value of quantity of markers in places and quantity of active channels of transitions* |
| `void` | `doStatistics(double dt)` |
| `void` | `doT()` — *used for describing other actions associated with transition markers output. Such as the output markers into the other Petri-object. The method is overridden in subclass.* |
| `void` | `eventMin()` — *determines the next event and its moment* |
| `java.util.ArrayList<PetriT>` | `findActiveT()` — *finds the set of transitions for which the firing condition is true and sorts it on priority value* |
| `static java.util.Comparator<PetriSim>` | `getComparatorByNum()` |
| `static java.util.Comparator<PetriSim>` | `getComparatorByPriority()` |
| `double` | `getCurrentTime()` |
| `PetriT` | `getEventMin()` |
| `java.lang.String` | `getId()` |
| `java.util.ArrayList<PetriP>` | `getListPositionsForStatistica()` |
| `java.lang.String` | `getName()` |
| `PetriNet` | `getNet()` |

### Важливі уточнення з Javadoc

- Метод статистики називається **`doStatistics()`** (не `doStatistica()`, як на діаграмі класів).
- **`findActiveT()` вже сортує** знайдені переходи за пріоритетом — окремо сортувати не треба.
- **`doT()` призначений саме для передачі маркерів в інший Петрі-об'єкт** — це офіційна
  точка розширення для зв'язків між об'єктами.
- Є два компаратори — `getComparatorByNum()` та `getComparatorByPriority()` —
  для впорядкування списку об'єктів (крок 3.2 алгоритму імітації).

## Графічний редактор — Discrete Event Simulation System

Застосунок із трьома вкладками:

| Вкладка | Призначення |
|---|---|
| **Net designer** | побудова мережі Петрі мишею (позиція / перехід / дуга) |
| **Model designer** | збирання моделі з Петрі-об'єктів |
| **Experiment designer** | планування серії експериментів |

Меню: `File`, `Edit`, `Save`, `Animate`, `Run`.

Нижня панель: `Net name`, `Time start`, **`Time modeling`**, `Animation speed`.

### Діалог «Transition parameters»

| Група | Поле |
|---|---|
| Basic parameters | `Name` |
| **Time delay** | `Delay mean value`; `Standard deviation`; `Time delay distribution` (випадний список); `Distribution (parameter name)` |
| **Transition priority** | `Priority value`; `Priority (parameter name)` |
| **Activation probability** | `Probability value` (за замовчуванням `1.0`) |

Ці поля — прямі відповідники полів `PetriT`: `timeServ`, `distribution`,
`parametr`, `priority`, `probability`.

### Готові мережі у списку редактора

`CreateNetAdmin()`, `CreateNetConsistency(double...)`, `CreateNetFriend()`,
`CreateNetFriendUsingCores...`, `CreateNetGenerator2(double...)`, `CreateNetMalware()`,
`CreateNetNewPool()`, `CreateNetTask(double a)`, `CreateNetTest3()`,
`CreateNetTestInfArc()`, `CreateNetTestStatistics()`, `CreateNetThread3()`,
`CreateNetThreadStartAndEnd...`

`CreateNetTestInfArc()` — тестова мережа для **інформаційних дуг**.
