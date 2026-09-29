---
discipline: Комп'ютерне моделювання дискретно-подійних систем
work: Комп'ютерний практикум № 2
topic: Об'єктно-орієнтований підхід до побудови імітаційних моделей дискретно-подійних систем
author: Соколов О. В.
course: IV
group: ІП-33
teacher: Коринецький Д. С.
department: Кафедра інформатики і програмної інженерії
year: 2026
logo: assets/kpi-logo.png
---

# Комп'ютерний практикум № 2

Практикум присвячений побудові імітаційних моделей дискретно-подійних систем на основі
об'єктно-орієнтованого підходу. Модель складається з елементів трьох типів – джерела
вимог CREATE, пристрою обслуговування з чергою PROCESS і виходу DISPOSE, – а модельний
час просувається за принципом найближчої події. У межах роботи реалізовано одноканальну
модель із розрахунком завантаження, модель за схемою з трьох послідовних пристроїв, її
верифікацію, а також розширення класу PROCESS на кілька ідентичних пристроїв і на вихід у
кілька наступних блоків, зокрема з поверненням у попередні.

Реалізація виконана мовою Python, структура класів повторює Java-лістинг методичних
вказівок, повний код наведено в додатку А. Кожна модель додатково звірена з аналітичним розв'язком відповідної системи
масового обслуговування.

# Постановка завдання

1. Реалізувати алгоритм імітації простої моделі обслуговування одним пристроєм з
   використанням об'єктно-орієнтованого підходу (5 балів).
2. Модифікувати алгоритм, додавши обчислення середнього завантаження пристрою (5 балів).
3. Створити модель за схемою, представленою на рисунку 2.1 методичних вказівок:
   CREATE → PROCESS 1 → PROCESS 2 → PROCESS 3 → DISPOSE (30 балів).
4. Виконати верифікацію моделі, змінюючи значення вхідних змінних та параметрів моделі.
   Навести результати верифікації у таблиці (10 балів).
5. Модифікувати клас PROCESS, щоб можна було його використовувати для моделювання
   процесу обслуговування кількома ідентичними пристроями (20 балів).
6. Модифікувати клас PROCESS, щоб можна було організовувати вихід в два і більше
   наступних блоків, в тому числі з поверненням у попередні блоки (30 балів).

Числових параметрів для схеми 2.1 методичні вказівки не задають. Прийнято параметри з
таблиці 1: усі часи розподілені експоненційно, у кожного пристрою 5 місць у черзі, час
моделювання $T = 10\,000$. Часи обслуговування навмисно різні, щоб у схемі було вузьке
місце і щоб при верифікації було видно, на які блоки впливає зміна параметра одного з них.

Таблиця 1 – Параметри моделі за схемою 2.1

| Блок | Середній час | Місць у черзі | Завантаження $\rho = \bar t_{обс}/\bar t_{надх}$ |
| --- | --- | --- | --- |
| CREATE | 2,0 (інтервал надходжень) | – | – |
| PROCESS 1 | 1,0 | 5 | 0,50 |
| PROCESS 2 | 1,5 | 5 | 0,75 |
| PROCESS 3 | 0,8 | 5 | 0,40 |

# Виконання

## Модель і алгоритм імітації

Модель описується класами, наведеними в таблиці 2. Кожен елемент зберігає момент
наступної події `tnext` і поточний час `tcurr`, реагує на надходження вимоги методом
`in_act`, на завершення події – методом `out_act`, і накопичує часову статистику методом
`do_statistics`.

Таблиця 2 – Класи моделі

| Клас | Призначення |
| --- | --- |
| `Element` | базовий елемент: `tnext`, `tcurr`, лічильник `quantity`, генерування затримки, маршрути до наступних елементів |
| `Create` | джерело вимог: у момент `tnext` створює вимогу, передає її далі й планує наступну |
| `Process` | пристрій обслуговування з обмеженою чергою: `state`, `queue`, відмови, статистика черги й завантаження |
| `Dispose` | вихід з моделі: рахує вимоги, що завершили маршрут |
| `Model` | цикл імітації за принципом найближчої події |
| `funrand` | генератори експоненційного, рівномірного й нормального законів |

Алгоритм імітації подано на рисунку 1. На кожному кроці знаходиться найближча подія,
статистика накопичується за інтервал до неї, після чого час просувається і виконуються
всі події, що припадають на цей момент. Накопичення статистики до просування часу
принципове: якщо спершу присвоїти `tcurr = tnext`, тривалість інтервалу дорівнюватиме
нулю і вся часова статистика обнулиться.

```mermaid
%%{init: {'theme':'neutral', 'flowchart': {'rankSpacing': 30, 'nodeSpacing': 26, 'wrappingWidth': 640}}}%%
flowchart TD
    A([Початок]) --> B[Створити елементи й зв'язати маршрути<br/>tcurr = 0, CREATE.tnext = 0]
    B --> C{tcurr < T?}
    C -- ні --> K[Розрахувати показники:<br/>середня черга, завантаження, ймовірність відмови]
    K --> L([Кінець])
    C -- так --> D[tnext = min tnext усіх елементів]
    D --> E[Для всіх елементів:<br/>do_statistics tnext − tcurr]
    E --> F[tcurr = tnext для всіх елементів]
    F --> G[out_act елемента найближчої події]
    G --> H[out_act решти елементів з tnext = tcurr]
    H --> C
```

Рисунок 1 – Блок-схема алгоритму імітації

Показники пристрою розраховуються так:

$$\bar q = \frac{1}{T}\sum_i q_i\,\Delta t_i, \qquad \bar\rho = \frac{1}{T}\sum_i s_i\,\Delta t_i, \qquad P_{відм} = \frac{N_{відм}}{N_{надх}},$$

де $q_i$ і $s_i$ – довжина черги та кількість зайнятих пристроїв на $i$-му інтервалі між
подіями, $\Delta t_i$ – тривалість інтервалу. У методичних вказівках кількість відмов
ділиться на кількість обслугованих вимог, а не на всі, що надійшли. Це завищує
ймовірність відмови, тому в роботі використано коректну формулу, а величина за формулою
методички обчислюється окремо для порівняння.

Для оцінювання кожного показника виконувалось від 20 до 30 незалежних прогонів з різними
початковими значеннями генератора. У таблицях наведено середнє за прогонами та половину
ширини 95 % довірчого інтервалу за розподілом Стьюдента.

## Завдання 1. Модель обслуговування одним пристроєм

Модель складається з ланцюга CREATE → PROCESS → DISPOSE. Коректність алгоритму
перевірено покроковою трасою з детермінованими часами: вимоги надходять у моменти 0, 3,
4, 8, тривалості обслуговування 2, 3, 1, 5. Послідовність подій і стан пристрою після
кожної з них наведено в таблиці 3, вони збігаються з ручним розрахунком. Третя вимога надходить при зайнятому пристрої, стає в чергу й починає
обслуговуватися в момент звільнення пристрою $t = 6$.

Таблиця 3 – Покрокова траса одноканальної моделі

| Момент | Подія | У черзі | Пристрій зайнятий |
| --- | --- | --- | --- |
| 0 | надходження V1 | 0 | 1 |
| 2 | звільнення W1 | 0 | 0 |
| 3 | надходження V2 | 0 | 1 |
| 4 | надходження V3 | 1 | 1 |
| 6 | звільнення W2 | 0 | 1 |
| 7 | звільнення W3 | 0 | 0 |
| 8 | надходження V4 | 0 | 1 |

![Покрокова траса](assets/01_trace.png)

Рисунок 2 – Кількість вимог в обслуговуванні та в черзі за покроковою трасою

Далі модель запущена з випадковими часами: інтервал надходжень exp(2,0), обслуговування
exp(1,0), 5 місць у черзі, $T = 1000$. За один прогін створено 511 вимог, обслуговано
509, відмовлено 1, середня довжина черги 0,4033. Окремий прогін – лише одна реалізація
випадкового процесу, тому точність моделі оцінюється статистично за серією прогонів
(завдання 2).

## Завдання 2. Середнє завантаження пристрою

Завантаження накопичується методом `do_statistics` як інтеграл стану пристрою за часом і
ділиться на час моделювання. Для перевірки одноканальна модель зіставлена з аналітичною
системою M/M/1/5 за 30 прогонами тривалістю $T = 10\,000$ (таблиця 4, рисунок 3).

Таблиця 4 – Одноканальна модель і аналітична M/M/1/5

| Показник | Імітація | Теорія | Відхилення |
| --- | --- | --- | --- |
| середнє завантаження | 0,4949 ± 0,0041 | 0,4961 | –0,2 % |
| середня довжина черги | 0,4467 ± 0,0108 | 0,4488 | –0,5 % |
| ймовірність відмови $N_{відм}/N_{надх}$ | 0,0076 ± 0,0008 | 0,0079 | –3,8 % |
| ймовірність відмови за методичкою $N_{відм}/N_{обсл}$ | 0,0077 ± 0,0008 | – | – |

Усі три теоретичні значення потрапляють у довірчі інтервали. Завантаження менше за
$\rho = 0{,}5$, бо частина вимог отримує відмову і пристрій не обслуговує їх:
$\bar\rho = \rho(1 - P_{відм})$.

![Порівняння з теорією](assets/02_single_vs_theory.png)

Рисунок 3 – Показники одноканальної моделі порівняно з M/M/1/5

Рисунок 4 показує, як оцінки залежать від часу моделювання. При $T = 100$ середня черга
занижена приблизно на 20 %: модель стартує з порожньої системи, і на короткому проміжку
початковий перехідний режим помітно впливає на середнє. Починаючи з $T \approx 3000$
оцінки стабілізуються біля теоретичних значень, тому для подальших експериментів прийнято
$T = 10\,000$.

![Збіжність](assets/03_convergence.png)

Рисунок 4 – Залежність оцінок від часу моделювання

## Завдання 3. Модель за схемою 2.1

Модель CREATE → PROCESS 1 → PROCESS 2 → PROCESS 3 → DISPOSE будується з тих самих класів
без змін: кожен пристрій передає обслужену вимогу наступному через `set_next`. Результати
для параметрів таблиці 1 наведено в таблиці 5 і на рисунку 5.

Таблиця 5 – Показники моделі за схемою 2.1 (20 прогонів, $T = 10\,000$)

| Пристрій | Середнє завантаження | Середня довжина черги | Ймовірність відмови |
| --- | --- | --- | --- |
| PROCESS 1 | 0,4946 ± 0,0038 | 0,4417 ± 0,0159 | 0,0073 ± 0,0007 |
| PROCESS 2 | 0,7114 ± 0,0044 | 1,1875 ± 0,0287 | 0,0457 ± 0,0029 |
| PROCESS 3 | 0,3760 ± 0,0037 | 0,2095 ± 0,0073 | 0,0010 ± 0,0003 |

PROCESS 2 є вузьким місцем: у нього найбільше завантаження, найдовша черга і найвища
ймовірність відмови. PROCESS 1 поводиться як окрема система M/M/1/5, його показники
збігаються з таблицею 4. Завантаження PROCESS 3 нижче за номінальне 0,40, оскільки до
нього доходять лише ті вимоги, що не отримали відмову в перших двох пристроях.

![Схема 2.1](assets/04_chain.png)

Рисунок 5 – Показники пристроїв моделі за схемою 2.1

## Завдання 4. Верифікація моделі

Верифікація виконана перевіркою напрямку реакції моделі: одна
вхідна змінна або параметр змінюється при фіксованих решті, і перевіряється, що вихідні
показники змінюються так, як цього вимагає логіка системи. Кожне значення оцінено за 20
прогонами. Результати наведено в таблиці 6, де $\rho_i$ – середнє завантаження, $q_i$ –
середня довжина черги, $P_2$ – ймовірність відмови PROCESS 2.

Таблиця 6 – Результати верифікації моделі за схемою 2.1

+------------------------------+----------+----------+--------+----------+--------+--------+----------+--------+
| Параметр                     | Значення | $\rho_1$ | $q_1$  | $\rho_2$ | $q_2$  | $P_2$  | $\rho_3$ | $q_3$  |
+==============================+==========+==========+========+==========+========+========+==========+========+
| інтервал надходжень          | 1,5      | 0,647    | 0,919  | 0,851    | 2,059  | 0,1250 | 0,449    | 0,323  |
|                              +----------+----------+--------+----------+--------+--------+----------+--------+
|                              | 2,0      | 0,495    | 0,442  | 0,711    | 1,187  | 0,0457 | 0,376    | 0,209  |
|                              +----------+----------+--------+----------+--------+--------+----------+--------+
|                              | 3,0      | 0,333    | 0,166  | 0,495    | 0,449  | 0,0076 | 0,262    | 0,089  |
+------------------------------+----------+----------+--------+----------+--------+--------+----------+--------+
| час обслуговування PROCESS 1 | 0,5      | 0,248    | 0,082  | 0,711    | 1,189  | 0,0492 | 0,379    | 0,210  |
|                              +----------+----------+--------+----------+--------+--------+----------+--------+
|                              | 1,0      | 0,495    | 0,442  | 0,711    | 1,187  | 0,0457 | 0,376    | 0,209  |
|                              +----------+----------+--------+----------+--------+--------+----------+--------+
|                              | 1,5      | 0,715    | 1,218  | 0,686    | 1,040  | 0,0329 | 0,365    | 0,192  |
+------------------------------+----------+----------+--------+----------+--------+--------+----------+--------+
| час обслуговування PROCESS 2 | 1,0      | 0,495    | 0,448  | 0,490    | 0,427  | 0,0063 | 0,391    | 0,239  |
|                              +----------+----------+--------+----------+--------+--------+----------+--------+
|                              | 1,5      | 0,495    | 0,442  | 0,711    | 1,187  | 0,0457 | 0,376    | 0,209  |
|                              +----------+----------+--------+----------+--------+--------+----------+--------+
|                              | 2,0      | 0,496    | 0,456  | 0,857    | 2,117  | 0,1359 | 0,343    | 0,165  |
+------------------------------+----------+----------+--------+----------+--------+--------+----------+--------+
| місць у черзі PROCESS 2      | 1        | 0,495    | 0,436  | 0,566    | 0,243  | 0,2390 | 0,302    | 0,094  |
|                              +----------+----------+--------+----------+--------+--------+----------+--------+
|                              | 5        | 0,495    | 0,442  | 0,711    | 1,187  | 0,0457 | 0,376    | 0,209  |
|                              +----------+----------+--------+----------+--------+--------+----------+--------+
|                              | 10       | 0,494    | 0,440  | 0,737    | 1,790  | 0,0085 | 0,390    | 0,237  |
+------------------------------+----------+----------+--------+----------+--------+--------+----------+--------+

Реакція моделі в усіх випадках відповідає логіці системи:

- збільшення інтервалу між надходженнями зменшує завантаження і черги всіх трьох
  пристроїв;
- збільшення часу обслуговування PROCESS 1 збільшує його завантаження й чергу, а потік у
  наступні пристрої дещо зменшується через зростання відмов у PROCESS 1;
- збільшення часу обслуговування PROCESS 2 збільшує його завантаження, чергу й відмови,
  зменшує завантаження PROCESS 3 і не впливає на PROCESS 1, що стоїть перед ним;
- збільшення черги PROCESS 2 зменшує ймовірність відмови в ньому з 0,239 до 0,0085,
  збільшує середню чергу і пропускає в PROCESS 3 більше вимог.

Усі 16 перевірок напрямку реакції виконано. Незмінність PROCESS 1 при зміні параметрів
PROCESS 2 перевірялась тим, що крайні оцінки лежать у межах довірчих інтервалів одна
одної. Графічно результати подано на рисунку 6.

![Верифікація](assets/05_verification.png)

Рисунок 6 – Реакція показників моделі на зміну параметрів

Додатково виконано дві перевірки, незалежні від випадковості. У детермінованому прогоні
зі сталими часами черги не утворюються, відмов немає, а завантаження пристроїв дорівнюють
0,5000, 0,7495 і 0,3992 при точних значеннях $\bar t_{обс}/\bar t_{надх}$ 0,50, 0,75 і
0,40. Розбіжність у третьому знаку зумовлена крайовими ефектами: перша вимога доходить до
другого й третього пристроїв не в момент 0, а останнє обслуговування обривається кінцем
моделювання. Крім того, у кожному прогоні виконується баланс
потоків: кожна створена вимога або отримала відмову, або вийшла з моделі, або ще
перебуває в ній.

## Завдання 5. Обслуговування кількома ідентичними пристроями

Клас PROCESS доповнено параметром `channels`. Замість одного моменту звільнення елемент
зберігає масив `busy_until` із моментом звільнення кожного пристрою, а його `tnext` – це
найменший з них. Так зберігається контракт циклу імітації: кожен елемент повідомляє лише
про свою найближчу подію. Вимога, що надійшла, займає будь-який вільний пристрій, інакше
стає в чергу або отримує відмову. У `out_act` звільняються всі пристрої, в яких
обслуговування завершилось у поточний момент, і кожен з них одразу бере вимогу з черги.
Стан `state` дорівнює кількості зайнятих пристроїв, тому при одному каналі поведінка
класу збігається з вихідною.

Правильність перевірено на детермінованому прикладі з двома пристроями і на серії
прогонів при інтенсивності надходжень $\lambda = 2$, середньому часі обслуговування 1,0,
5 місцях у черзі та кількості пристроїв $c$ від 1 до 4. Результати порівняно з
аналітичною системою M/M/c/5 (таблиця 7, рисунок 7).

Таблиця 7 – Багатоканальний PROCESS і аналітична M/M/c/5 (20 прогонів, $T = 10\,000$)

| $c$ | $P_{відм}$ імітація | $P_{відм}$ теорія | $\bar q$ імітація | $\bar q$ теорія | зайнято каналів, імітація | теорія |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 0,5050 ± 0,0022 | 0,5039 | 4,075 ± 0,012 | 4,063 | 0,992 ± 0,001 | 0,992 |
| 2 | 0,1339 ± 0,0028 | 0,1333 | 2,003 ± 0,027 | 2,000 | 1,733 ± 0,006 | 1,733 |
| 3 | 0,0204 ± 0,0010 | 0,0203 | 0,598 ± 0,014 | 0,600 | 1,957 ± 0,009 | 1,959 |
| 4 | 0,0026 ± 0,0004 | 0,0027 | 0,151 ± 0,005 | 0,155 | 1,991 ± 0,010 | 1,995 |

Усі 12 теоретичних значень потрапляють у 95 % довірчі інтервали. Перехід від одного
пристрою до двох зменшує ймовірність відмови майже вчетверо, а четвертий пристрій майже не
змінює середню кількість зайнятих каналів, яка наближається до $\lambda\bar t_{обс} = 2$.

![Багатоканальний PROCESS](assets/06_multichannel.png)

Рисунок 7 – Показники багатоканального PROCESS порівняно з M/M/c/5

## Завдання 6. Вихід у кілька наступних блоків

До класу `Element` додано метод `set_routes`, який задає список наступних елементів з
ймовірностями переходу. Залишок ймовірності до одиниці трактується як вихід з моделі.
Після завершення обслуговування наступний блок обирається за рівномірно розподіленим
випадковим числом. Наступний елемент може бути будь-яким, зокрема тим, з якого вимога
прийшла раніше, тому маршрути з поверненням задаються так само, як і прямі. Вимога
передається далі лише після того, як пристрій звільнився і взяв наступну вимогу з черги:
інакше при поверненні в той самий блок вона застала б його зайнятим.

Для перевірки обрано відкриту мережу, для якої існує аналітичний розв'язок. Вимоги надходять з
інтервалом exp(2,0) у СМО1 (обслуговування 0,6). Після неї вимога з ймовірністю 0,15
переходить у СМО2 (0,3), з ймовірністю 0,13 – у СМО3 (0,4), з ймовірністю 0,30 – у
двоканальну СМО4 (0,1), з ймовірністю 0,42 виходить з мережі. З СМО2–СМО4 вимога
повертається в СМО1. Черги необмежені. Модель одночасно перевіряє багатоканальний
пристрій із завдання 5.

Аналітичні інтенсивності потоків знаходяться з рівнянь балансу
$\lambda = \lambda_{зовн} + \lambda P$, звідки $\lambda_1 = 0{,}5 / 0{,}42 = 1{,}190$,
після чого кожен вузол розраховується як незалежна система M/M/c (мережа Джексона).
Результати 20 прогонів тривалістю $T = 20\,000$ наведено в таблиці 8 і на рисунку 8.

Таблиця 8 – Мережа з поверненням і аналітичний розв'язок

| Вузол | Зайнято каналів, імітація | Теорія | Середня черга, імітація | Теорія |
| --- | --- | --- | --- | --- |
| СМО1 | 0,7170 ± 0,0048 | 0,7143 | 1,8131 ± 0,0662 | 1,7857 |
| СМО2 | 0,0534 ± 0,0006 | 0,0536 | 0,0030 ± 0,0001 | 0,0030 |
| СМО3 | 0,0621 ± 0,0009 | 0,0619 | 0,0039 ± 0,0002 | 0,0041 |
| СМО4 | 0,0358 ± 0,0004 | 0,0357 | 0,00001 | 0,00001 |

Частоти переходів після СМО1 становлять 0,149, 0,130, 0,301 і 0,420 при заданих 0,15,
0,13, 0,30 і 0,42. Кожна вимога в середньому проходить через СМО1 $2{,}382 \pm 0{,}008$
рази при теоретичних $1/0{,}42 = 2{,}381$. Усі показники збігаються з аналітичним
розв'язком у межах довірчих інтервалів.

![Мережа з поверненням](assets/07_network.png)

Рисунок 8 – Показники мережі з поверненням порівняно з аналітичним розв'язком

# Висновок

У роботі побудовано об'єктно-орієнтовану імітаційну модель дискретно-подійної системи з
просуванням часу за принципом найближчої події. Модель складається з класів CREATE,
PROCESS і DISPOSE, структура яких відповідає методичним вказівкам.

Одноканальна модель відтворює ручний розрахунок покрокової траси і збігається з аналітичною
системою M/M/1/5: відхилення середнього завантаження від теоретичного становить 0,2 %,
середньої довжини черги – 0,5 %, усі теоретичні значення лежать у 95 % довірчих
інтервалах. Встановлено, що формула ймовірності відмови з методичних вказівок ділить
кількість відмов на кількість обслугованих вимог замість усіх, що надійшли, і завищує
результат.

У моделі за схемою 2.1 вузьким місцем є PROCESS 2 із завантаженням 0,71 та ймовірністю
відмови 0,046. Верифікація за напрямком реакції дала очікуваний результат у всіх 16
перевірках, модель також пройшла детермінований прогін і перевірку балансу потоків.

Розширений клас PROCESS коректно моделює обслуговування кількома ідентичними пристроями:
для 1–4 пристроїв усі 12 показників збігаються з аналітичною системою M/M/c/5. Вихід у
кілька блоків з поверненням у попередні перевірено на відкритій мережі з чотирьох вузлів: завантаження,
черги, частоти переходів і середня кількість проходжень через СМО1 збігаються з
аналітичним розв'язком.

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# Додаток А. Програмний код

## А.1. Модуль funrand.py

Генератори часових затримок – аналог FunRand з методички (с. 8).

```python
"""Генератори часових затримок — аналог FunRand з методички (с. 8)."""

import math

import numpy as np

_rng = np.random.default_rng(0)


def seed(value: int) -> None:
    """Перезапустити генератор: один seed — один відтворюваний прогін."""
    global _rng
    _rng = np.random.default_rng(value)


def _uniform01() -> float:
    # Нуль відкидаємо, бо ln 0 = -inf — той самий прийом, що й у методичці.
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
```

## А.2. Модуль elements.py

Елементи моделі: Element, Create, Process, Dispose – аналог класів методички (§2.3).

```python
"""Елементи моделі: Element, Create, Process, Dispose — аналог класів методички (§2.3).

Розширення порівняно з Java-лістингом, кожне зворотно сумісне:
  - Process.channels — кілька ідентичних пристроїв (завдання 5);
  - Element.set_routes — вихід у кілька блоків за ймовірностями, з поверненням
    у попередні (завдання 6);
  - Process рахує завантаження (завдання 2) і ймовірність відмови від усіх
    вимог, що надійшли, а не від обслугованих, як у методичці.
"""

import math
from collections import Counter
from collections.abc import Iterable

import funrand

INF = math.inf


class Element:
    _next_id = 0

    def __init__(
        self,
        name: str,
        delay_mean: float = 1.0,
        delay_dev: float = 0.0,
        distribution: str = "exp",
        delays: Iterable[float] | None = None,
    ):
        self.id = Element._next_id
        Element._next_id += 1
        self.name = name
        self.delay_mean = delay_mean
        self.delay_dev = delay_dev
        self.distribution = distribution
        # Задана наперед послідовність затримок — для покрокової траси.
        self._delays = iter(delays) if delays is not None else None
        self.tnext = INF
        self.tcurr = 0.0
        self.quantity = 0
        self.routes: list[tuple[Element | None, float]] = []
        self.routed = Counter()

    def set_next(self, element: "Element") -> None:
        self.routes = [(element, 1.0)]

    def set_routes(self, routes: list[tuple["Element", float]]) -> None:
        """Маршрути за ймовірностями; залишок до 1 — вихід з моделі."""
        total = sum(p for _, p in routes)
        if total > 1 + 1e-9:
            raise ValueError(f"{self.name}: сума ймовірностей {total} > 1")
        self.routes = list(routes)
        if 1 - total > 1e-12:
            self.routes.append((None, 1 - total))

    def next_element(self) -> "Element | None":
        if not self.routes:
            return None
        if len(self.routes) == 1:
            return self.routes[0][0]
        u = funrand.unif(0.0, 1.0)
        acc = 0.0
        for element, p in self.routes:
            acc += p
            if u < acc:
                return element
        return self.routes[-1][0]

    def pass_on(self) -> None:
        nxt = self.next_element()
        self.routed[nxt.name if nxt else "вихід"] += 1
        if nxt is not None:
            nxt.in_act()

    def get_delay(self) -> float:
        if self._delays is not None:
            return next(self._delays, INF)
        match self.distribution:
            case "exp":
                return funrand.exp(self.delay_mean)
            case "unif":
                # delay_dev тут — півширина інтервалу, а не стандартне відхилення.
                return funrand.unif(
                    self.delay_mean - self.delay_dev, self.delay_mean + self.delay_dev
                )
            case "norm":
                return funrand.norm(self.delay_mean, self.delay_dev)
            case "const":
                return self.delay_mean
        raise ValueError(f"невідомий закон {self.distribution!r}")

    def in_act(self) -> None:
        pass

    def out_act(self) -> None:
        self.quantity += 1

    def do_statistics(self, delta: float) -> None:
        pass

    def result(self, time: float) -> dict:
        return {"name": self.name, "quantity": self.quantity}


class Create(Element):
    """Джерело вимог. Перша вимога — у момент 0, як у методичці."""

    def __init__(self, name: str, delay_mean: float = 1.0, **kwargs):
        super().__init__(name, delay_mean, **kwargs)
        self.tnext = 0.0

    def out_act(self) -> None:
        super().out_act()
        self.tnext = self.tcurr + self.get_delay()
        self.pass_on()


class Process(Element):
    """Пристрій обслуговування з чергою.

    channels > 1 — кілька ідентичних пристроїв: у кожного свій момент
    звільнення, а tnext елемента — найближчий з них. Так зберігається контракт
    циклу імітації «один елемент — одна найближча подія».
    """

    def __init__(
        self,
        name: str,
        delay_mean: float = 1.0,
        *,
        channels: int = 1,
        max_queue: float = INF,
        **kwargs,
    ):
        super().__init__(name, delay_mean, **kwargs)
        self.channels = channels
        self.max_queue = max_queue
        self.busy_until = [INF] * channels
        self.queue = 0
        self.arrivals = 0
        self.failure = 0
        self.mean_queue = 0.0
        self.busy_time = 0.0

    @property
    def state(self) -> int:
        """Кількість зайнятих пристроїв; для одного каналу — 0 або 1, як у методичці."""
        return sum(t < INF for t in self.busy_until)

    def _refresh(self) -> None:
        self.tnext = min(self.busy_until)

    def in_act(self) -> None:
        self.arrivals += 1
        free = next((i for i, t in enumerate(self.busy_until) if t == INF), None)
        if free is not None:
            self.busy_until[free] = self.tcurr + self.get_delay()
        elif self.queue < self.max_queue:
            self.queue += 1
        else:
            self.failure += 1
        self._refresh()

    def out_act(self) -> None:
        done = 0
        for i, t in enumerate(self.busy_until):
            if t == self.tcurr:
                super().out_act()
                done += 1
                self.busy_until[i] = INF
                if self.queue > 0:
                    self.queue -= 1
                    self.busy_until[i] = self.tcurr + self.get_delay()
        self._refresh()
        # Передаємо вимоги далі вже після звільнення: маршрут може вести назад у цей же блок.
        for _ in range(done):
            self.pass_on()

    def do_statistics(self, delta: float) -> None:
        self.mean_queue += self.queue * delta
        self.busy_time += self.state * delta

    def result(self, time: float) -> dict:
        load = self.busy_time / time
        return {
            "name": self.name,
            "arrivals": self.arrivals,
            "served": self.quantity,
            "failure": self.failure,
            "p_failure": self.failure / self.arrivals if self.arrivals else 0.0,
            # Помилка методички: failure / quantity — від обслугованих, а не від усіх, що надійшли.
            "p_failure_manual": self.failure / self.quantity if self.quantity else 0.0,
            "mean_queue": self.mean_queue / time,
            "mean_load": load,
            "utilization": load / self.channels,
            "in_queue": self.queue,
            "in_service": self.state,
            "routed": dict(self.routed),
        }


class Dispose(Element):
    """Вихід з моделі. Лише рахує вимоги, що завершили маршрут."""

    def in_act(self) -> None:
        self.quantity += 1
```

## А.3. Модуль model.py

Цикл імітації за принципом найближчої події – аналог класу Model методички.

```python
"""Цикл імітації за принципом найближчої події — аналог класу Model методички."""

from elements import INF, Create, Dispose, Element, Process


class Model:
    def __init__(self, elements: list[Element], trace: bool = False):
        self.elements = elements
        self.trace = trace
        self.log: list[dict] = []
        self.tcurr = 0.0

    def simulate(self, time: float) -> dict:
        tcurr = 0.0
        for e in self.elements:
            e.tcurr = tcurr
        while tcurr < time:
            # 1. Найближча подія.
            tnext = min(e.tnext for e in self.elements)
            if tnext == INF:
                break
            event = next(e for e in self.elements if e.tnext == tnext)
            # 2. Статистика за інтервал — ДО просування часу, інакше delta = 0.
            for e in self.elements:
                e.do_statistics(tnext - tcurr)
            # 3. Просунути час.
            tcurr = tnext
            for e in self.elements:
                e.tcurr = tcurr
            # 4. Подія, а за нею 5 — одночасні події в інших елементах.
            event.out_act()
            for e in self.elements:
                if e.tnext == tcurr:
                    e.out_act()
            if self.trace:
                self.log.append(self._snapshot(tcurr, event))
        self.tcurr = tcurr
        return self.results()

    def _snapshot(self, t: float, event: Element) -> dict:
        return {
            "time": t,
            "event": event.name,
            "state": {
                e.name: {"queue": e.queue, "busy": e.state}
                for e in self.elements
                if isinstance(e, Process)
            },
        }

    def results(self) -> dict:
        t = self.tcurr
        created = sum(e.quantity for e in self.elements if isinstance(e, Create))
        processes = [e for e in self.elements if isinstance(e, Process)]
        left = sum(e.quantity for e in self.elements if isinstance(e, Dispose))
        # Вимоги, що вийшли без DISPOSE (маршрут «вихід»), рахуємо з лічильників маршрутів.
        exited = sum(e.routed.get("вихід", 0) for e in self.elements)
        return {
            "time": t,
            "created": created,
            "left": left + exited,
            "failed": sum(p.failure for p in processes),
            "in_system": sum(p.queue + p.state for p in processes),
            "elements": {e.name: e.result(t) for e in self.elements},
        }
```

## А.4. Модуль theory.py

Аналітичні розв'язки для звірки імітації: M/M/c/K і відкрита мережа СМО.

```python
"""Аналітичні розв'язки для звірки імітації: M/M/c/K і відкрита мережа СМО."""

import math

import numpy as np


def mmck(lam: float, mean_service: float, channels: int = 1, max_queue: float = math.inf) -> dict:
    """Система M/M/c з max_queue місцями в черзі (inf — черга не обмежена).

    Повертає ймовірність відмови, середню довжину черги і середню кількість
    зайнятих пристроїв — ті самі показники, що рахує Process.
    """
    a = lam * mean_service
    c = channels
    if math.isinf(max_queue):
        if a >= c:
            raise ValueError("необмежена черга при a >= c не має стаціонарного режиму")
        top = c + 2000
    else:
        top = c + int(max_queue)
    n = np.arange(top + 1)
    log_p = np.where(
        n <= c,
        n * math.log(a) - np.array([math.lgamma(k + 1) for k in n]),
        c * math.log(a) - math.lgamma(c + 1) + (n - c) * math.log(a / c),
    )
    p = np.exp(log_p - log_p.max())
    p /= p.sum()
    p_fail = 0.0 if math.isinf(max_queue) else float(p[-1])
    return {
        "p_failure": p_fail,
        "mean_queue": float(np.sum(np.maximum(n - c, 0) * p)),
        "mean_load": a * (1 - p_fail),
        "utilization": a * (1 - p_fail) / c,
    }


def open_network(
    lam_ext: list[float], routing: list[list[float]], mean_service: list[float], channels: list[int]
) -> list[dict]:
    """Відкрита мережа з необмеженими чергами (мережа Джексона).

    routing[i][j] — ймовірність переходу з вузла i у вузол j. Інтенсивності
    потоків знаходяться з рівнянь балансу λ = λ_ext + λ·P, а далі кожен вузол
    розраховується як незалежна M/M/c.
    """
    p = np.array(routing, dtype=float)
    lam = np.linalg.solve(np.eye(len(lam_ext)) - p.T, np.array(lam_ext, dtype=float))
    return [
        {"lambda": float(l), **mmck(float(l), t, c)}
        for l, t, c in zip(lam, mean_service, channels, strict=True)
    ]
```

## А.5. Модуль experiment.py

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
from elements import Element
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


def run(build: Callable[[], list[Element]], time: float, seed: int) -> dict:
    funrand.seed(seed)
    return Model(build()).simulate(time)


def replicate(
    build: Callable[[], list[Element]], time: float, n: int = 30, base_seed: int = 1
) -> list[dict]:
    return [run(build, time, base_seed + i) for i in range(n)]


def summary(values: list[float], confidence: float = 0.95) -> Estimate:
    """Середнє і півширина довірчого інтервалу за t-розподілом Стьюдента."""
    x = np.asarray(values, dtype=float)
    half = stats.t.ppf((1 + confidence) / 2, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
    return {"mean": float(x.mean()), "half": float(half)}


def metric(runs: list[dict], element: str, key: str) -> Estimate:
    return summary([r["elements"][element][key] for r in runs])


def save_json(name: str, data: dict) -> None:
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def save_fig(fig, name: str) -> None:
    fig.tight_layout()
    fig.savefig(OUT / name, bbox_inches="tight")
    plt.close(fig)
```

## А.6. Модуль task1_2.py

Завдання 1–2: модель обслуговування одним пристроєм і середнє завантаження.

```python
"""Завдання 1–2: модель обслуговування одним пристроєм і середнє завантаження.

1. Покрокова траса з детермінованими часами — звірка з ручним розрахунком.
2. Контрольний прогін на T = 1000.
3. 30 незалежних прогонів — порівняння з аналітичною M/M/1/5.
4. Збіжність показників зі зростанням часу моделювання.
"""

import matplotlib.pyplot as plt
import theory
from elements import Create, Dispose, Process
from experiment import metric, replicate, run, save_fig, save_json
from model import Model

CREATE_MEAN, PROCESS_MEAN, MAX_QUEUE = 2.0, 1.0, 5

# Ручний розрахунок: V — надходження, W — звільнення пристрою; V3 чекає в черзі.
TRACE_EXPECTED = [
    ("V1", 0, 1),
    ("W1", 0, 0),
    ("V2", 0, 1),
    ("V3", 1, 1),
    ("W2", 0, 1),
    ("W3", 0, 0),
    ("V4", 0, 1),
]


def build_single(create_mean=CREATE_MEAN, process_mean=PROCESS_MEAN, max_queue=MAX_QUEUE):
    c = Create("CREATE", create_mean)
    p = Process("PROCESS", process_mean, max_queue=max_queue)
    d = Dispose("DISPOSE")
    c.set_next(p)
    p.set_next(d)
    return [c, p, d]


def trace() -> list[dict]:
    # Надходження в моменти 0, 3, 4, 8; обслуговування 2, 3, 1, 5.
    c = Create("CREATE", delays=[3, 1, 4])
    p = Process("PROCESS", delays=[2, 3, 1, 5])
    d = Dispose("DISPOSE")
    c.set_next(p)
    p.set_next(d)
    model = Model([c, p, d], trace=True)
    model.simulate(8.5)
    rows, v, w = [], 0, 0
    for entry in model.log[: len(TRACE_EXPECTED)]:
        if entry["event"] == "CREATE":
            v += 1
            label = f"V{v}"
        else:
            w += 1
            label = f"W{w}"
        s = entry["state"]["PROCESS"]
        rows.append({"time": entry["time"], "event": label, "queue": s["queue"], "busy": s["busy"]})
    return rows


def plot_trace(rows):
    fig, ax = plt.subplots(figsize=(9, 3.4))
    times = [0.0] + [r["time"] for r in rows] + [8.5]
    queue = [0] + [r["queue"] for r in rows]
    busy = [0] + [r["busy"] for r in rows]
    ax.step(times, busy + busy[-1:], where="post", lw=2.2, label="в обслуговуванні")
    ax.step(times, queue + queue[-1:], where="post", lw=2.2, ls="--", label="у черзі")
    for r in rows:
        ax.annotate(r["event"], (r["time"], 1.12), ha="center", fontsize=10, color="0.25")
        ax.axvline(r["time"], color="0.85", lw=0.8, zorder=0)
    ax.set_ylim(-0.1, 1.9)
    ax.set_yticks([0, 1])
    ax.set_xlabel("модельний час")
    ax.set_title("Покрокова траса одноканальної моделі")
    ax.legend(loc="upper right", ncol=2)
    save_fig(fig, "01_trace.png")


def reference_run() -> dict:
    r = run(build_single, 1000.0, seed=2026)
    e = r["elements"]["PROCESS"]
    return {
        "created": r["created"],
        "served": e["served"],
        "failure": e["failure"],
        "mean_queue": e["mean_queue"],
        "mean_load": e["mean_load"],
        "p_failure": e["p_failure"],
        "p_failure_manual": e["p_failure_manual"],
    }


def against_theory() -> dict:
    runs = replicate(build_single, 10_000.0, n=30)
    th = theory.mmck(1 / CREATE_MEAN, PROCESS_MEAN, 1, MAX_QUEUE)
    keys = ["mean_load", "mean_queue", "p_failure"]
    sim = {k: metric(runs, "PROCESS", k) for k in keys}
    sim["p_failure_manual"] = metric(runs, "PROCESS", "p_failure_manual")
    return {"theory": th, "sim": sim, "runs": len(runs), "time": 10_000.0}


def plot_theory(res):
    labels = {
        "mean_load": "середнє завантаження",
        "mean_queue": "середня довжина черги",
        "p_failure": "ймовірність відмови",
    }
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6))
    for ax, (k, title) in zip(axes, labels.items(), strict=True):
        s, t = res["sim"][k], res["theory"][k]
        ax.bar(["імітація"], [s["mean"]], yerr=[s["half"]], capsize=6, color="#4c78a8")
        ax.bar(["теорія M/M/1/5"], [t], color="#f58518")
        ax.set_title(title)
        top = s["mean"] + s["half"]
        ax.set_ylim(0, 1.3 * max(top, t))
        label = f"{s['mean']:.4f}\n±{s['half']:.4f}"
        ax.text(0, top, label, ha="center", va="bottom", fontsize=9)
        ax.text(1, t, f"{t:.4f}", ha="center", va="bottom", fontsize=9)
    fig.suptitle(
        "Одноканальна модель: 30 прогонів по T = 10 000, 95 % довірчі інтервали",
        fontsize=11,
        y=1.02,
    )
    save_fig(fig, "02_single_vs_theory.png")


def convergence() -> dict:
    th = theory.mmck(1 / CREATE_MEAN, PROCESS_MEAN, 1, MAX_QUEUE)
    horizons = [100, 300, 1000, 3000, 10_000, 30_000]
    out = {"horizons": horizons, "theory": th, "mean_load": [], "mean_queue": []}
    for T in horizons:
        runs = replicate(build_single, float(T), n=20, base_seed=100)
        out["mean_load"].append(metric(runs, "PROCESS", "mean_load"))
        out["mean_queue"].append(metric(runs, "PROCESS", "mean_queue"))
    return out


def plot_convergence(conv):
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
    for ax, key, title in zip(
        axes,
        ["mean_load", "mean_queue"],
        ["середнє завантаження", "середня довжина черги"],
        strict=True,
    ):
        m = [s["mean"] for s in conv[key]]
        h = [s["half"] for s in conv[key]]
        ax.errorbar(conv["horizons"], m, yerr=h, fmt="o-", capsize=4, label="імітація, 20 прогонів")
        ax.axhline(conv["theory"][key], color="#f58518", ls="--", label="теорія")
        ax.set_xscale("log")
        ax.set_xlabel("час моделювання T")
        ax.set_title(title)
        ax.legend()
    save_fig(fig, "03_convergence.png")


def main():
    rows = trace()
    trace_ok = [(r["event"], r["queue"], r["busy"]) for r in rows] == TRACE_EXPECTED
    plot_trace(rows)
    ref = reference_run()
    res = against_theory()
    plot_theory(res)
    conv = convergence()
    plot_convergence(conv)
    save_json(
        "task1_2.json",
        {"trace": rows, "trace_ok": trace_ok, "reference": ref, "theory": res, "convergence": conv},
    )

    print(f"покрокова траса: {'збігається' if trace_ok else 'НЕ збігається'}")
    print(
        f"прогін T=1000: створено {ref['created']}, обслуговано {ref['served']}, "
        f"відмов {ref['failure']}, черга {ref['mean_queue']:.4f}, "
        f"завантаження {ref['mean_load']:.4f}"
    )
    for k in ["mean_load", "mean_queue", "p_failure"]:
        s = res["sim"][k]
        print(f"{k:12s} імітація {s['mean']:.4f} ± {s['half']:.4f}   теорія {res['theory'][k]:.4f}")
    manual = res["sim"]["p_failure_manual"]["mean"]
    print(f"відмова за формулою методички (failure/served): {manual:.4f}")


if __name__ == "__main__":
    main()
```

## А.7. Модуль task3_4.py

Завдання 3–4: модель за схемою 2.1 і її верифікація.

```python
"""Завдання 3–4: модель за схемою 2.1 і її верифікація.

Схема: CREATE → PROCESS 1 → PROCESS 2 → PROCESS 3 → DISPOSE.
Верифікація — перевірка напрямку реакції: змінюємо одну вхідну
змінну чи параметр і дивимось, чи змінюються вихідні показники так, як
цього вимагає логіка моделі.
"""

from itertools import pairwise
from typing import TypedDict

import matplotlib.pyplot as plt
from elements import Create, Dispose, Process
from experiment import Estimate, metric, replicate, run, save_fig, save_json

TIME = 10_000.0
RUNS = 20
BASE = {"create": 2.0, "p1": 1.0, "p2": 1.5, "p3": 0.8, "q1": 5, "q2": 5, "q3": 5}
NAMES = ["PROCESS 1", "PROCESS 2", "PROCESS 3"]


def build_chain(**overrides):
    cfg = BASE | overrides
    dist = cfg.get("dist", "exp")
    c = Create("CREATE", cfg["create"], distribution=dist)
    ps = [
        Process(name, cfg[f"p{i}"], max_queue=cfg[f"q{i}"], distribution=dist)
        for i, name in enumerate(NAMES, start=1)
    ]
    d = Dispose("DISPOSE")
    c.set_next(ps[0])
    ps[0].set_next(ps[1])
    ps[1].set_next(ps[2])
    ps[2].set_next(d)
    return [c, *ps, d]


def balance(r: dict) -> dict:
    """Кожна вимога або відмовлена, або вийшла, або ще в системі."""
    total = r["failed"] + r["left"] + r["in_system"]
    return {"created": r["created"], "accounted": total, "ok": total == r["created"]}


def measure(**overrides) -> dict:
    runs = replicate(lambda: build_chain(**overrides), TIME, n=RUNS)
    out = {}
    for name in NAMES:
        out[name] = {k: metric(runs, name, k) for k in ["mean_load", "mean_queue", "p_failure"]}
    out["balance_ok"] = all(balance(r)["ok"] for r in runs)
    return out


class Experiment(TypedDict):
    id: str
    param: str
    label: str
    values: list[float]
    expect: str
    check: list[tuple[str, str, str]]


# Кожен рядок: що змінюємо, значення, і яку реакцію вимагає логіка моделі.
EXPERIMENTS: list[Experiment] = [
    {
        "id": "λ",
        "param": "create",
        "label": "середній інтервал надходжень",
        "values": [1.5, 2.0, 3.0],
        "expect": "інтервал ↑ ⇒ завантаження, черги і відмови в усіх пристроях ↓",
        "check": [(n, k, "down") for n in NAMES for k in ["mean_load", "mean_queue"]],
    },
    {
        "id": "t2",
        "param": "p2",
        "label": "середній час обслуговування PROCESS 2",
        "values": [1.0, 1.5, 2.0],
        "expect": "час P2 ↑ ⇒ завантаження, черга і відмови P2 ↑; потік у P3 ↓; P1 не змінюється",
        "check": [
            ("PROCESS 2", "mean_load", "up"),
            ("PROCESS 2", "mean_queue", "up"),
            ("PROCESS 2", "p_failure", "up"),
            ("PROCESS 3", "mean_load", "down"),
            ("PROCESS 1", "mean_load", "flat"),
        ],
    },
    {
        "id": "q2",
        "param": "q2",
        "label": "місць у черзі PROCESS 2",
        "values": [1, 5, 10],
        "expect": "черга P2 довша ⇒ відмови P2 ↓, середня черга P2 ↑, у P3 проходить більше",
        "check": [
            ("PROCESS 2", "p_failure", "down"),
            ("PROCESS 2", "mean_queue", "up"),
            ("PROCESS 3", "mean_load", "up"),
        ],
    },
    {
        "id": "t1",
        "param": "p1",
        "label": "середній час обслуговування PROCESS 1",
        "values": [0.5, 1.0, 1.5],
        "expect": "час P1 ↑ ⇒ завантаження і черга P1 ↑",
        "check": [("PROCESS 1", "mean_load", "up"), ("PROCESS 1", "mean_queue", "up")],
    },
]


def trend(series: list[Estimate], direction: str) -> bool:
    means = [s["mean"] for s in series]
    halves = [s["half"] for s in series]
    if direction == "up":
        return all(b > a for a, b in pairwise(means))
    if direction == "down":
        return all(b < a for a, b in pairwise(means))
    # «не змінюється» — крайні значення в межах довірчих інтервалів одне одного
    return abs(means[-1] - means[0]) <= halves[0] + halves[-1]


def verification() -> list[dict]:
    rows = []
    for exp in EXPERIMENTS:
        results = [measure(**{exp["param"]: v}) for v in exp["values"]]
        checks = []
        for name, key, direction in exp["check"]:
            series = [res[name][key] for res in results]
            checks.append(
                {
                    "element": name,
                    "metric": key,
                    "direction": direction,
                    "ok": trend(series, direction),
                }
            )
        rows.append(
            {**exp, "results": results, "checks": checks, "ok": all(c["ok"] for c in checks)}
        )
    return rows


def deterministic() -> dict:
    """Детермінований прогін: без черг і відмов, завантаження рівно t / інтервал."""
    r = run(lambda: build_chain(dist="const"), 1000.0, seed=0)
    loads = {n: r["elements"][n]["mean_load"] for n in NAMES}
    expected = {n: BASE[f"p{i}"] / BASE["create"] for i, n in enumerate(NAMES, start=1)}
    queues = {n: r["elements"][n]["mean_queue"] for n in NAMES}
    fails = {n: r["elements"][n]["failure"] for n in NAMES}
    ok = all(abs(loads[n] - expected[n]) < 1e-2 for n in NAMES) and not any(fails.values())
    return {"loads": loads, "expected": expected, "queues": queues, "failures": fails, "ok": ok}


def plot_chain(base: dict):
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6))
    titles = {
        "mean_load": "середнє завантаження",
        "mean_queue": "середня довжина черги",
        "p_failure": "ймовірність відмови",
    }
    for ax, (key, title) in zip(axes, titles.items(), strict=True):
        m = [base[n][key]["mean"] for n in NAMES]
        h = [base[n][key]["half"] for n in NAMES]
        ax.bar(["P1", "P2", "P3"], m, yerr=h, capsize=5, color=["#4c78a8", "#e45756", "#4c78a8"])
        ax.set_title(title)
    fig.suptitle(
        "Схема 2.1 з базовими параметрами: P2 — вузьке місце (20 прогонів, T = 10 000)",
        fontsize=11,
        y=1.02,
    )
    save_fig(fig, "04_chain.png")


def plot_verification(rows: list[dict]):
    fig, axes = plt.subplots(2, 2, figsize=(11, 7))
    for ax, row in zip(axes.flat, rows, strict=True):
        for name, color in zip(NAMES, ["#4c78a8", "#e45756", "#54a24b"], strict=True):
            key = "p_failure" if row["id"] == "q2" and name == "PROCESS 2" else "mean_load"
            m = [res[name][key]["mean"] for res in row["results"]]
            h = [res[name][key]["half"] for res in row["results"]]
            label = f"{name}: {'відмови' if key == 'p_failure' else 'завантаження'}"
            ax.errorbar(row["values"], m, yerr=h, fmt="o-", capsize=4, color=color, label=label)
        ax.set_xlabel(row["label"])
        ax.set_title(f"{row['label']} — {'✓' if row['ok'] else '✗'}", fontsize=10)
        ax.legend(fontsize=8)
    save_fig(fig, "05_verification.png")


def main():
    base = measure()
    det = deterministic()
    rows = verification()
    plot_chain(base)
    plot_verification(rows)
    save_json(
        "task3_4.json",
        {"base": base, "deterministic": det, "verification": rows, "runs": RUNS, "time": TIME},
    )

    print("базова схема (20 прогонів, T = 10 000):")
    for n in NAMES:
        s = base[n]
        print(
            f"  {n}: завантаження {s['mean_load']['mean']:.3f}, "
            f"черга {s['mean_queue']['mean']:.3f}, відмови {s['p_failure']['mean']:.4f}"
        )
    print(f"  баланс потоків: {'сходиться' if base['balance_ok'] else 'НЕ сходиться'}")
    print(f"детермінований прогін: {'OK' if det['ok'] else 'FAIL'} {det['loads']}")
    for row in rows:
        mark = "OK" if row["ok"] else "FAIL"
        print(f"{mark}  {row['label']}: {row['expect']}")
        for c in row["checks"]:
            if not c["ok"]:
                print(f"      не виконано: {c}")


if __name__ == "__main__":
    main()
```

## А.8. Модуль task5.py

Завдання 5: PROCESS з кількома ідентичними пристроями.

```python
"""Завдання 5: PROCESS з кількома ідентичними пристроями.

Кожен канал має свій момент звільнення, tnext елемента — найближчий з них.
Звірка з аналітичною M/M/c/K при c = 1…4 і однаковому навантаженні.
"""

from typing import TypedDict

import matplotlib.pyplot as plt
import theory
from elements import Create, Dispose, Process
from experiment import Estimate, metric, replicate, save_fig, save_json

CREATE_MEAN, PROCESS_MEAN, MAX_QUEUE = 0.5, 1.0, 5
CHANNELS = [1, 2, 3, 4]
TIME, RUNS = 10_000.0, 20
KEYS = {
    "p_failure": "ймовірність відмови",
    "mean_queue": "середня довжина черги",
    "mean_load": "середня кількість зайнятих каналів",
}


class Row(TypedDict):
    channels: int
    sim: dict[str, Estimate]
    theory: dict[str, float]
    within: dict[str, bool]


def build(channels: int):
    c = Create("CREATE", CREATE_MEAN)
    p = Process("PROCESS", PROCESS_MEAN, channels=channels, max_queue=MAX_QUEUE)
    d = Dispose("DISPOSE")
    c.set_next(p)
    p.set_next(d)
    return [c, p, d]


def main():
    rows: list[Row] = []
    for ch in CHANNELS:
        runs = replicate(lambda ch=ch: build(ch), TIME, n=RUNS)
        th = theory.mmck(1 / CREATE_MEAN, PROCESS_MEAN, ch, MAX_QUEUE)
        sim = {k: metric(runs, "PROCESS", k) for k in [*KEYS, "utilization"]}
        inside = {k: abs(sim[k]["mean"] - th[k]) <= sim[k]["half"] for k in KEYS}
        rows.append({"channels": ch, "sim": sim, "theory": th, "within": inside})

    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8))
    for ax, (key, title) in zip(axes, KEYS.items(), strict=True):
        ax.errorbar(
            CHANNELS,
            [r["sim"][key]["mean"] for r in rows],
            yerr=[r["sim"][key]["half"] for r in rows],
            fmt="o",
            capsize=5,
            ms=7,
            label="імітація, 20 прогонів",
        )
        ax.plot(
            CHANNELS,
            [r["theory"][key] for r in rows],
            "--",
            color="#f58518",
            label="теорія M/M/c/5",
        )
        ax.set_xticks(CHANNELS)
        ax.set_xlabel("кількість каналів c")
        ax.set_title(title)
        ax.legend(fontsize=8)
    fig.suptitle(
        "Багатоканальний PROCESS: λ = 2, середній час обслуговування 1, 5 місць у черзі",
        fontsize=11,
        y=1.02,
    )
    save_fig(fig, "06_multichannel.png")
    save_json("task5.json", {"rows": rows, "time": TIME, "runs": RUNS})

    for r in rows:
        s, t = r["sim"], r["theory"]
        print(
            f"c={r['channels']}: "
            f"відмови {s['p_failure']['mean']:.4f} (теорія {t['p_failure']:.4f}), "
            f"черга {s['mean_queue']['mean']:.3f} ({t['mean_queue']:.3f}), "
            f"зайнято {s['mean_load']['mean']:.3f} ({t['mean_load']:.3f})"
        )


if __name__ == "__main__":
    main()
```

## А.9. Модуль task6.py

Завдання 6: вихід PROCESS у кілька блоків, з поверненням у попередні.

```python
"""Завдання 6: вихід PROCESS у кілька блоків, з поверненням у попередні.

Модель — відкрита мережа з відомим аналітичним розв'язком: після СМО1 вимога
йде в СМО2, СМО3, СМО4 або виходить; з СМО2–СМО4 повертається в СМО1.
СМО4 двоканальна, тож тест перевіряє одразу завдання 5 і 6.
"""

from typing import TypedDict

import matplotlib.pyplot as plt
import numpy as np
import theory
from elements import Create, Dispose, Process
from experiment import Estimate, metric, replicate, save_fig, save_json, summary

TIME, RUNS = 20_000.0, 20
NODES = ["СМО1", "СМО2", "СМО3", "СМО4"]
MEANS = [0.6, 0.3, 0.4, 0.1]
CHANNELS = [1, 1, 1, 2]
ROUTES = {"СМО2": 0.15, "СМО3": 0.13, "СМО4": 0.30}


class NodeRow(TypedDict):
    node: str
    sim_queue: Estimate
    sim_load: Estimate
    theory: dict


def build():
    c = Create("CREATE", 2.0)
    s = {n: Process(n, t, channels=k) for n, t, k in zip(NODES, MEANS, CHANNELS, strict=True)}
    d = Dispose("DISPOSE")
    c.set_next(s["СМО1"])
    s["СМО1"].set_routes([(s[n], p) for n, p in ROUTES.items()] + [(d, 1 - sum(ROUTES.values()))])
    for n in ["СМО2", "СМО3", "СМО4"]:
        s[n].set_next(s["СМО1"])
    return [c, *s.values(), d]


def analytic() -> list[dict]:
    return theory.open_network(
        [1 / 2.0, 0, 0, 0],
        [[0, *ROUTES.values()], [1, 0, 0, 0], [1, 0, 0, 0], [1, 0, 0, 0]],
        MEANS,
        CHANNELS,
    )


def main():
    runs = replicate(build, TIME, n=RUNS)
    net = analytic()
    sim = {
        n: {k: metric(runs, n, k) for k in ["mean_queue", "mean_load", "arrivals"]} for n in NODES
    }

    # Частоти маршрутів із СМО1 і кількість проходжень через СМО1 на одну вимогу.
    shares = {}
    for target in [*ROUTES, "DISPOSE"]:
        shares[target] = summary(
            [
                r["elements"]["СМО1"]["routed"].get(target, 0) / r["elements"]["СМО1"]["served"]
                for r in runs
            ]
        )
    visits = summary([r["elements"]["СМО1"]["arrivals"] / r["created"] for r in runs])

    table: list[NodeRow] = []
    for i, n in enumerate(NODES):
        table.append(
            {
                "node": n,
                "sim_queue": sim[n]["mean_queue"],
                "sim_load": sim[n]["mean_load"],
                "theory": net[i],
            }
        )

    fig, axes = plt.subplots(1, 3, figsize=(13, 3.9))
    x = np.arange(len(NODES))
    for ax, key, title, log in [
        (axes[0], "mean_load", "середня кількість зайнятих каналів", False),
        (axes[1], "mean_queue", "середня довжина черги (лог. шкала)", True),
    ]:
        m = [sim[n][key]["mean"] for n in NODES]
        h = [sim[n][key]["half"] for n in NODES]
        ax.bar(x - 0.2, m, 0.4, yerr=h, capsize=4, label="імітація, 20 прогонів", color="#4c78a8")
        th = [row["theory"][key] for row in table]
        ax.bar(x + 0.2, th, 0.4, label="аналітичний розв'язок", color="#f58518")
        ax.set_xticks(x, NODES)
        ax.set_title(title)
        if log:
            ax.set_yscale("log")
        ax.legend(fontsize=8)
    targets = [*ROUTES, "DISPOSE"]
    expected = [*ROUTES.values(), 1 - sum(ROUTES.values())]
    axes[2].bar(
        np.arange(4) - 0.2,
        [shares[t]["mean"] for t in targets],
        0.4,
        label="імітація",
        color="#4c78a8",
    )
    axes[2].bar(np.arange(4) + 0.2, expected, 0.4, label="задано", color="#f58518")
    axes[2].set_xticks(np.arange(4), ["→ СМО2", "→ СМО3", "→ СМО4", "→ вихід"])
    axes[2].set_title("куди йдуть вимоги після СМО1")
    axes[2].legend(fontsize=8)
    fig.suptitle(
        "Мережа з поверненням у СМО1: імітація проти аналітичного розв'язку",
        fontsize=11,
        y=1.02,
    )
    save_fig(fig, "07_network.png")
    save_json(
        "task6.json",
        {
            "table": table,
            "shares": shares,
            "visits": visits,
            "visits_theory": 1 / (1 - sum(ROUTES.values())),
            "time": TIME,
            "runs": RUNS,
        },
    )

    for row in table:
        q, load = row["sim_queue"], row["sim_load"]
        print(
            f"{row['node']}: зайнято {load['mean']:.4f} ± {load['half']:.4f} "
            f"(теорія {row['theory']['mean_load']:.4f}), "
            f"черга {q['mean']:.5f} ± {q['half']:.5f} (теорія {row['theory']['mean_queue']:.5f})"
        )
    v = f"{visits['mean']:.3f} ± {visits['half']:.3f}"
    print(f"проходжень через СМО1 на вимогу: {v} (теорія {1 / 0.42:.3f})")
    for t, e in zip(targets, expected, strict=True):
        print(f"  частка → {t}: {shares[t]['mean']:.4f} ± {shares[t]['half']:.4f} (задано {e:.2f})")


if __name__ == "__main__":
    main()
```

## А.10. Модуль verify.py

Швидка звірка моделі з еталонами для демонстрації на захисті.

```python
"""Швидка звірка моделі з еталонами для демонстрації на захисті."""

import sys

import task1_2
import task3_4
import task6
import theory
from elements import Create, Dispose, Process
from experiment import metric, replicate, run
from model import Model


def check_trace() -> bool:
    rows = task1_2.trace()
    return [(r["event"], r["queue"], r["busy"]) for r in rows] == task1_2.TRACE_EXPECTED


def check_two_channels() -> bool:
    # Надходження 0, 1, 2; обслуговування по 3; два канали: третя вимога чекає до t = 3.
    c = Create("CREATE", delays=[1, 1])
    p = Process("PROCESS", channels=2, delays=[3, 3, 3])
    d = Dispose("DISPOSE")
    c.set_next(p)
    p.set_next(d)
    model = Model([c, p, d], trace=True)
    model.simulate(10.0)
    got = [
        (e["time"], e["state"]["PROCESS"]["queue"], e["state"]["PROCESS"]["busy"])
        for e in model.log
    ]
    expected = [(0, 0, 1), (1, 0, 2), (2, 1, 2), (3, 0, 2), (4, 0, 1), (6, 0, 0)]
    return got == expected and d.quantity == 3


def check_balance() -> bool:
    ok = True
    for seed in range(5):
        r = run(task3_4.build_chain, 5000.0, seed=seed)
        ok &= task3_4.balance(r)["ok"]
        r = run(task6.build, 5000.0, seed=seed)
        ok &= r["created"] == r["left"] + r["in_system"] + r["failed"]
    return ok


def check_mm1k() -> bool:
    runs = replicate(task1_2.build_single, 10_000.0, n=15)
    th = theory.mmck(0.5, 1.0, 1, 5)
    return all(
        abs(metric(runs, "PROCESS", k)["mean"] - th[k]) <= 2 * metric(runs, "PROCESS", k)["half"]
        for k in ["mean_load", "mean_queue", "p_failure"]
    )


def check_network() -> bool:
    runs = replicate(task6.build, 10_000.0, n=10)
    return all(
        abs(metric(runs, n, "mean_load")["mean"] - th["mean_load"]) < 0.02
        for n, th in zip(task6.NODES, task6.analytic(), strict=True)
    )


CHECKS = [
    ("траса одноканальної моделі = ручний розрахунок", check_trace),
    ("траса двоканальної моделі на детермінованих часах", check_two_channels),
    ("баланс потоків у схемі 2.1 і в мережі з поверненням", check_balance),
    ("одноканальна модель ≈ аналітична M/M/1/5", check_mm1k),
    ("мережа з поверненням ≈ аналітичний розв'язок мережі Джексона", check_network),
]


def main():
    failed = 0
    for title, fn in CHECKS:
        ok = fn()
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {title}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
```
