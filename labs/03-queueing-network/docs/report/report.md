---
discipline: Комп'ютерне моделювання дискретно-подійних систем
work: Комп'ютерний практикум № 3
topic: Побудова імітаційної моделі системи з використанням формалізму моделі масового обслуговування
author: Соколов О. В.
course: IV
group: ІП-33
teacher: Коринецький Д. С.
department: Кафедра інформатики і програмної інженерії
year: 2026
logo: assets/kpi-logo.png
---

# Комп'ютерний практикум № 3

Мета практикуму – побудувати універсальний алгоритм імітації мережі масового
обслуговування і застосувати його до двох систем: банку для автомобілістів і
приймального відділення лікарні. Мережа складається з джерел вимог, систем масового
обслуговування (СМО) з одним або кількома каналами і чергою та маршрутів між ними.
Маршрут обирається за заданою ймовірністю, за пріоритетом або за правилом, що залежить
від вимоги чи стану мережі.

Реалізація виконана мовою Python на основі об'єктно-орієнтованої моделі з попереднього
практикуму, повний код наведено в додатку А.

# Постановка завдання

1. Реалізувати універсальний алгоритм імітації моделі масового обслуговування з
   багатоканальним обслуговуванням, з вибором маршруту за пріоритетом або за заданою
   ймовірністю (30 балів).
2. Скласти формалізовану модель масового обслуговування банку для автомобілістів і
   реалізувати її з використанням побудованого універсального алгоритму (30 балів).
3. Скласти формалізовану модель приймального відділення лікарні та реалізувати її з
   використанням побудованого універсального алгоритму (40 балів).

Умови задач 2 і 3 та прийняті припущення наведено у відповідних розділах.

# Виконання

## Універсальний алгоритм імітації

Модель описується класами з таблиці 1. Вимога в мережі – об'єкт `Job` з типом і
моментом входу в мережу. Це потрібно для двох речей: від типу вимоги може залежати час
обслуговування, маршрут і місце в черзі, а момент входу дає змогу порахувати час
перебування кожної вимоги в мережі.

Таблиця 1 – Класи моделі

| Клас | Призначення |
| ------------------------------- | --------------------------------------------------------------------- |
| `Job` | вимога: поточний тип, тип при надходженні, момент входу в мережу |
| `Element` | базовий елемент: `tnext`, `tcurr`, лічильник `quantity`, маршрут до наступного елемента |
| `Create` | джерело вимог: у момент `tnext` створює вимогу, передає її далі й планує наступну |
| `Process` | СМО: кілька каналів, черга з обмеженням довжини, FIFO, LIFO або пріоритет вимог, відмови, статистика |
| `Dispose` | вихід з мережі: час перебування вимог за типами, моменти виходу |
| `Model` | цикл імітації за принципом найближчої події |
| `funrand` | генератори експоненційного, рівномірного, нормального законів, закону Ерланга і дискретної величини |

Маршрут від елемента до наступного задається одним із трьох способів:

1. За ймовірністю: наступна СМО обирається методом оберненої функції за рівномірно
   розподіленим числом, залишок суми ймовірностей до одиниці означає вихід з мережі.
2. За пріоритетом: вимога йде в першу за списком СМО, яка може її прийняти, тобто має
   вільний канал або вільне місце в черзі. Якщо всі заповнені, вимога отримує відмову.
3. Функцією від вимоги: правило, що залежить від типу вимоги або стану мережі,
   наприклад вибір смуги з меншою кількістю машин.

Кількість каналів СМО може бути необмеженою. Така СМО моделює чисту затримку, наприклад
перехід хворого між відділеннями, коли ніхто нікого не чекає. Ненульовий початковий
стан задається окремо: зайняті канали з моментами звільнення і вимоги в черзі.

Алгоритм імітації подано на рисунку 1. На кожному кроці знаходиться найближча подія,
статистика накопичується за інтервал до неї, після чого час просувається і виконуються
всі події цього моменту. Вимога, що завершила обслуговування, передається далі вже після
звільнення каналу, бо маршрут може вести назад у ту саму СМО. Наприкінці кроку
перевіряються правила, які залежать від стану кількох СМО одночасно, наприклад переїзд
машини на іншу смугу.

```mermaid
%%{init: {'theme':'neutral', 'flowchart': {'rankSpacing': 28, 'nodeSpacing': 24, 'wrappingWidth': 640}}}%%
flowchart TD
    A([Початок]) --> B[Створити елементи, задати маршрути і початковий стан<br/>tcurr = 0]
    B --> C{tcurr < T?}
    C -- ні --> K[Розрахувати показники СМО і час перебування вимог]
    K --> L([Кінець])
    C -- так --> D[tnext = min tnext усіх елементів]
    D --> E[Для всіх елементів:<br/>do_statistics tnext − tcurr]
    E --> F[tcurr = tnext для всіх елементів]
    F --> G[out_act усіх елементів з tnext = tcurr:<br/>звільнити канал, взяти вимогу з черги, передати вимогу маршрутом]
    G --> H[Перевірити правила, що залежать від стану мережі]
    H --> C
```

Рисунок 1 – Блок-схема алгоритму імітації мережі масового обслуговування

Показники СМО і мережі розраховуються так:

$$\bar q = \frac{1}{T}\sum_i q_i\,\Delta t_i, \qquad \bar s = \frac{1}{T}\sum_i s_i\,\Delta t_i,$$

$$P_{відм} = \frac{N_{відм}}{N_{надх}}, \qquad \bar t = \frac{1}{N}\sum_j \left(t_j^{вих} - t_j^{вх}\right),$$

де $q_i$ і $s_i$ – довжина черги та кількість зайнятих каналів на $i$-му інтервалі між
подіями, $\Delta t_i$ – тривалість інтервалу, $t_j^{вх}$ і $t_j^{вих}$ – моменти входу
$j$-ї вимоги в мережу і виходу з неї. Для одноканальної СМО $\bar s$ – це завантаження
пристрою.

Закон Ерланга порядку $k$ із середнім $m$ генерується як сума $k$ незалежних
експоненційних величин із середнім $m/k$:

$$r = -\frac{m}{k}\sum_{i=1}^{k}\ln\zeta_i,$$

де $\zeta_i$ – рівномірно розподілені на $(0;1)$ числа.

Кожен показник оцінювався за 30 незалежними прогонами з різними початковими значеннями
генератора. У таблицях наведено середнє за прогонами та половину ширини 95 % довірчого
інтервалу за розподілом Стьюдента.

## Завдання 1. Перевірка універсального алгоритму

Алгоритм перевірено на мережі з чотирьох СМО, для якої відомий аналітичний розв'язок
(рисунок 2). Вимоги надходять з інтервалом $\exp(2)$ у СМО1. Після обслуговування вимога
з ймовірністю 0,15 переходить у СМО2, з ймовірністю 0,13 – у СМО3, з ймовірністю 0,30 –
у двоканальну СМО4 і повертається в СМО1, а з ймовірністю 0,42 залишає мережу. Черги
необмежені, усі часи розподілені експоненційно.

![Еталонна мережа](assets/05_benchmark_scheme.png){width=15cm}

Рисунок 2 – Еталонна мережа масового обслуговування

Результати 30 прогонів по $T = 10\,000$ наведено в таблиці 2 і на рисунку 3. Для всіх
чотирьох СМО аналітичні значення лежать у довірчих інтервалах. Отже, багатоканальне обслуговування і
вибір маршруту за ймовірністю, зокрема з поверненням у попередню СМО, реалізовано
коректно.

Таблиця 2 – Еталонна мережа: імітація і аналітичний розрахунок

| СМО | Середня черга (імітація) | Середня черга (аналітично) | Середня зайнятість каналів (імітація) | Середня зайнятість каналів (аналітично) |
| ------------- | -------------------- | ---------------------- | ---------------------- | ----------------------- |
| СМО1 | 1,763 ± 0,075 | 1,786 | 0,7136 ± 0,0046 | 0,714 |
| СМО2 | 0,0029 ± 0,0002 | 0,003 | 0,0535 ± 0,0007 | 0,054 |
| СМО3 | 0,0039 ± 0,0003 | 0,004 | 0,0615 ± 0,0011 | 0,062 |
| СМО4 | < 0,0001 | 0,00001 | 0,0357 ± 0,0004 | 0,036 |

![Еталонна мережа – результати](assets/01_benchmark.png)

Рисунок 3 – Показники еталонної мережі: імітація і аналітичний розрахунок

Вибір маршруту за пріоритетом перевірено на окремому прикладі. Вимоги надходять з
інтервалом $\exp(1)$ в основну одноканальну СМО з часом обслуговування $\exp(0{,}9)$ і
чергою на 2 місця. Без резервної СМО це система M/M/1/3, ймовірність відмови якої
дорівнює

$$P_{відм} = \frac{\rho^3(1-\rho)}{1-\rho^4} = \frac{0{,}9^3 \cdot 0{,}1}{1-0{,}9^4} = 0{,}212.$$

Модель дала $0{,}2120 \pm 0{,}0032$. Далі додано резервну СМО з такими самими
параметрами і маршрут за пріоритетом: вимога йде в основну СМО, а коли та заповнена – у
резервну. Результати наведено в таблиці 3: частка втрачених вимог зменшилась з 21,2 % до
1,4 %, а резервна СМО прийняла близько 20 % вимог.

Таблиця 3 – Маршрут за пріоритетом: основна і резервна СМО (30 прогонів, $T = 10\,000$)

| Варіант | Надійшло в основну СМО | Надійшло в резервну СМО | Частка втрачених вимог |
| ------------------------- | ------------------------- | ------------------------ | -------------------------- |
| без резервної СМО | 9999,5 ± 43,0 | – | 0,2120 ± 0,0032 |
| з резервною СМО | 8014,6 ± 27,1 | 1975,5 ± 23,4 | 0,0140 ± 0,0008 |

## Завдання 2. Банк для автомобілістів

У банку два віконця, кожне з окремим касиром і під'їзною смугою. Інтервали між
прибуттями клієнтів розподілені експоненційно із середнім 0,5, тривалість обслуговування
в обох касирів – експоненційно із середнім 0,3. На кожній смузі в черзі може стояти не
більше трьох машин, тож у банку разом з двома, що обслуговуються, не більше восьми. Клієнт
обирає смугу з коротшою чергою, а при рівних чергах і при їх відсутності – першу. Якщо
місця немає, клієнт виїжджає і вважається втраченим. Останній у черзі може перейти на
іншу смугу, якщо різниця довжин черг становить не менше двох машин.

Початковий стан: обидва касири зайняті, тривалість поточного обслуговування нормальна з
середнім 1 і середньоквадратичним відхиленням 0,3; у кожній черзі по дві машини; перше
прибуття – у момент 0,1.

Формалізовану модель подано на рисунку 4. Кожне віконце – одноканальна СМО з чергою на
три місця. Смугу обирає маршрут-функція, а переїзд між смугами перевіряється після
кожної події як правило, що залежить від стану обох СМО.

![Модель банку](assets/06_bank_scheme.png){width=15cm}

Рисунок 4 – Формалізована модель банку для автомобілістів

Прийнято такі припущення:

1. Смуги порівнюються за кількістю машин разом з тією, що обслуговується. Інакше клієнт
   став би в чергу до зайнятого касира, коли другий вільний.
2. Шість машин початкового стану вважаються такими, що увійшли в банк у момент 0.
3. Тривалість години пік в одиницях часу не задана, тому основний прогін має тривалість
   $T = 1000$, а вплив початкового стану досліджено окремо.

Результати 30 прогонів наведено в таблиці 4.

Таблиця 4 – Показники банку (30 прогонів, $T = 1000$)

| Показник | Значення |
| ------------------------------------------------------------ | ---------------------------------------- |
| 1\) середнє завантаження касира 1 | 0,415 ± 0,004 |
| 1\) середнє завантаження касира 2 | 0,192 ± 0,003 |
| 2\) середнє число клієнтів у банку | 0,701 ± 0,010 |
| 3\) середній інтервал між від'їздами клієнтів | 0,496 ± 0,005 |
| 4\) середній час перебування клієнта в банку | 0,348 ± 0,004 |
| 5\) середня черга на смузі 1 | 0,068 ± 0,003 |
| 5\) середня черга на смузі 2 | 0,026 ± 0,002 |
| 6\) відсоток клієнтів, яким відмовлено | 0,035 ± 0,019 % |
| 7\) число змін смуги за $T = 1000$ | 13,1 ± 1,5 |

Перший касир завантажений більш ніж удвічі сильніше за другого: коли обидва вільні,
клієнт їде на першу смугу, тож другий касир працює переважно тоді, коли перший зайнятий.
Сумарне завантаження $0{,}415 + 0{,}192 = 0{,}607$ збігається з інтенсивністю навантаження
$0{,}3/0{,}5 = 0{,}6$. Результати узгоджуються з формулою Літтла: середнє число клієнтів у
банку $2 \cdot 0{,}348 = 0{,}696$ відповідає виміряному $0{,}701$, а середній інтервал між
від'їздами $0{,}496$ – середньому інтервалу між прибуттями $0{,}5$. Відмов майже немає:
обидві смуги заповнюються одночасно рідко. За 1000 одиниць часу клієнти змінюють смугу
в середньому 13 разів на приблизно 2000 прибуттів.

На рисунку 5 показано кількість машин на кожній смузі на початку одного прогону. Обидві
черги, заповнені на старті, розходяться приблизно за дві одиниці часу, після чого машини
на другій смузі з'являються переважно тоді, коли перша зайнята.

![Машини на смугах](assets/02_bank_lanes.png)

Рисунок 5 – Кількість машин на смугах на початку прогону

Вплив початкового стану показано на рисунку 6 і в таблиці 5: середнє число клієнтів у
банку порівнюється для заданого початкового стану і для порожнього банку при різній
тривалості прогону. Для коротких прогонів шість машин початкового стану суттєво завищують
середнє: за 10 одиниць часу – 1,86 проти 0,64. З тривалістю прогону вплив зменшується, і
при $T = 1000$ обидва варіанти дають близькі значення 0,70 і 0,69. Отже, якщо годину пік
вважати короткою відносно часу обслуговування, результат моделювання суттєво залежить
від початкового стану, і його потрібно задавати так, як у постановці.

Таблиця 5 – Середнє число клієнтів у банку залежно від тривалості прогону

| Тривалість прогону | Заданий початковий стан | Порожній банк |
| ----------------------------- | ------------------------------------- | ---------------------------------- |
| 5 | 2,967 ± 0,287 | 0,618 ± 0,103 |
| 10 | 1,856 ± 0,163 | 0,640 ± 0,086 |
| 20 | 1,275 ± 0,118 | 0,678 ± 0,076 |
| 50 | 0,922 ± 0,053 | 0,667 ± 0,047 |
| 100 | 0,800 ± 0,032 | 0,677 ± 0,032 |
| 300 | 0,728 ± 0,019 | 0,686 ± 0,018 |
| 1000 | 0,701 ± 0,010 | 0,690 ± 0,011 |

![Вплив початкового стану](assets/04_bank_initial_state.png)

Рисунок 6 – Середнє число клієнтів у банку залежно від тривалості прогону

## Завдання 3. Приймальне відділення лікарні

У лікарню надходять хворі трьох типів з інтервалом $\exp(15)$ хвилин. Частки типів і
середній час реєстрації наведено в таблиці 6.

Таблиця 6 – Типи хворих

| Тип | Опис | Частка | Середній час реєстрації, хв |
| ------------- | --------------------------------------- | -------------------- | ----------------------------- |
| 1 | пройшли обстеження, направлені на лікування | 0,5 | 15 |
| 2 | хочуть у лікарню, обстеження не завершене | 0,1 | 40 |
| 3 | лише попереднє обстеження | 0,4 | 30 |

У приймальному відділенні працюють два чергові лікарі, які першими беруть хворих типу 1.
Після реєстрації хворі типу 1 ідуть у палату з одним із трьох супровідних (рівномірно
від 3 до 8 хв); якщо всі супровідні зайняті, хворий чекає в приймальному. Хворі типів 2 і
3 самі йдуть у лабораторію (рівномірно від 2 до 5 хв), реєструються там (закон Ерланга,
середнє 4,5 хв, $k = 3$) і здають аналізи в одного з двох лаборантів (закон Ерланга,
середнє 4 хв, $k = 2$). Після аналізів хворий типу 3 залишає лікарню, а хворий типу 2
повертається в приймальне (рівномірно від 2 до 5 хв) і далі розглядається як хворий типу 1.

Формалізовану модель подано на рисунку 7. Приймальне відділення, супровід, реєстратура і
лаборанти – СМО з чергою, переходи між відділеннями – СМО з необмеженою кількістю
каналів. Після приймального маршрут залежить від поточного типу хворого, після
лабораторії – від типу при надходженні. Хворому типу 2 при поверненні присвоюється тип 1,
тож у черзі до лікарів він отримує пріоритет.

![Модель лікарні](assets/07_hospital_scheme.png){width=11cm}

Рисунок 7 – Формалізована модель приймального відділення лікарні

Прийнято такі припущення:

1. Закон розподілу часу реєстрації в приймальному не заданий, лише середнє, тому прийнято
   експоненційний.
2. Хворий типу 2 після повернення реєструється як тип 1, тобто 15 хв, а його час у
   системі рахується від першого надходження.
3. Супровідний зайнятий, поки веде хворого в палату; його повернення не моделюється.
4. Модель починає роботу з порожньої лікарні, прогін має тривалість $T = 50\,000$ хв,
   щоб перехідний період не впливав на середні.

Результати 30 прогонів наведено в таблицях 7 і 8 та на рисунку 8.

Таблиця 7 – Час у системі та інтервал між прибуттями в лабораторію (30 прогонів, $T = 50\,000$ хв)

| Показник | Значення, хв |
| ------------------------------------------------------------ | ---------------------------------------- |
| час у системі хворого типу 1 (до палати) | 34,28 ± 0,48 |
| час у системі хворого типу 2 (до палати) | 163,98 ± 7,91 |
| час у системі хворого типу 3 (до виходу з лабораторії) | 117,36 ± 6,70 |
| інтервал між прибуттями хворих у лабораторію | 30,17 ± 0,32 |

Таблиця 8 – Завантаження і черги СМО лікарні

| СМО | Каналів | Середня кількість зайнятих каналів | Середня черга |
| ------------------------------ | ------------------ | ---------------------------- | ------------------------ |
| приймальне відділення | 2 | 1,650 ± 0,016 | 3,043 ± 0,255 |
| супровід у палату | 3 | 0,219 ± 0,002 | < 0,001 |
| реєстратура лабораторії | 1 | 0,150 ± 0,002 | 0,017 ± 0,001 |
| лаборанти | 2 | 0,133 ± 0,002 | < 0,001 |

![Час у системі за типами](assets/03_hospital_time.png)

Рисунок 8 – Середній час у системі за типами хворих

Інтервал між прибуттями в лабораторію 30,17 хв відповідає розрахунку: у лабораторію йдуть
хворі типів 2 і 3, тобто половина всіх, тому середній інтервал $15/0{,}5 = 30$ хв.
Завантаження всіх СМО також збігається з розрахунком за середніми. Наприклад, на одного
хворого в приймальному припадає в середньому $0{,}5 \cdot 15 + 0{,}1 \cdot 40 + 0{,}4 \cdot 30 = 23{,}5$
хв реєстрації, плюс $0{,}1 \cdot 15 = 1{,}5$ хв повторної реєстрації хворих типу 2, тож
лікарі зайняті в середньому $25/15 = 1{,}67$ з двох, а модель дала 1,65.

Вузьке місце – приймальне відділення: лікарі зайняті на 83 %, і в черзі в середньому
три хворих. Через пріоритет хворі типу 1 чекають недовго й потрапляють у палату в
середньому за 34 хв, з яких 15 хв – реєстрація і близько 5,5 хв – дорога. Хворі типу 3
чекають у черзі значно довше, бо їх постійно обганяють хворі типу 1, тому їхній час у
системі – 117 хв, хоча саме обслуговування й дорога займають близько 42 хв. Найдовше в системі
перебувають хворі типу 2 – 164 хв: вони двічі проходять приймальне, причому вперше без
пріоритету, а також лабораторію. Супровідні, реєстратура і лаборанти завантажені мало,
черги в них практично не утворюються. Отже, скоротити час перебування в лікарні можна
лише розвантаженням приймального відділення, наприклад третім черговим лікарем.

# Висновок

У роботі реалізовано універсальний алгоритм імітації мережі масового обслуговування з
багатоканальними СМО, чергами FIFO, LIFO або з пріоритетом вимог і вибором маршруту за
ймовірністю, за пріоритетом або за правилом, що залежить від вимоги чи стану мережі.
Вимога в мережі має тип і момент входу, що дає змогу рахувати час перебування за типами.

Алгоритм перевірено на мережі з чотирьох СМО з поверненням вимог: середні черги і
зайнятість каналів усіх СМО збігаються з аналітичним розрахунком. Маршрут за пріоритетом
перевірено на системі з резервною СМО: без неї модель відтворює ймовірність відмови
M/M/1/3, 0,212, а резервна СМО зменшує втрати до 1,4 %.

Для банку для автомобілістів отримано: завантаження касирів 0,415 і 0,192, середнє число
клієнтів у банку 0,70, середній інтервал між від'їздами 0,50, середній час перебування
0,35, середні черги 0,068 і 0,026, відмов 0,035 %, близько 13 змін смуги за 1000 одиниць
часу. Результати узгоджуються з формулою Літтла. Початковий стан помітно впливає на
показники коротких прогонів і практично не впливає при $T = 1000$.

Для лікарні середній час у системі становить 34 хв для хворих типу 1, 164 хв для типу 2 і
117 хв для типу 3, середній інтервал між прибуттями в лабораторію – 30 хв. Вузьким місцем
є приймальне відділення із завантаженням лікарів 83 %, а пріоритет хворих типу 1 суттєво
збільшує очікування хворих типів 2 і 3.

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

## А.5. Модуль task1.py

Завдання 1: перевірка універсального алгоритму на еталонній мережі та маршрут за пріоритетом.

```python
"""Завдання 1: перевірка універсального алгоритму на еталонній мережі та маршрут за пріоритетом."""

from typing import TypedDict

import funrand
import matplotlib.pyplot as plt
import numpy as np
from elements import Create, Dispose, Process
from experiment import Estimate, fmt, metric, replicate, save_fig, save_json, summary
from model import Model

ANALYTIC = {
    "СМО1": {"mean_queue": 1.786, "mean_load": 0.714},
    "СМО2": {"mean_queue": 0.003, "mean_load": 0.054},
    "СМО3": {"mean_queue": 0.004, "mean_load": 0.062},
    "СМО4": {"mean_queue": 0.00001, "mean_load": 0.036},
}


class BenchRow(TypedDict):
    name: str
    queue: Estimate
    load: Estimate
    ref: dict[str, float]


def benchmark() -> Model:
    c = Create("Надходження", lambda job: funrand.exp(2.0))
    q1 = Process("СМО1", lambda job: funrand.exp(0.6))
    q2 = Process("СМО2", lambda job: funrand.exp(0.3))
    q3 = Process("СМО3", lambda job: funrand.exp(0.4))
    q4 = Process("СМО4", lambda job: funrand.exp(0.1), channels=2)
    c.set_next(q1)
    q1.set_routes([(q2, 0.15), (q3, 0.13), (q4, 0.30)])
    for q in (q2, q3, q4):
        q.set_next(q1)
    return Model([c, q1, q2, q3, q4])


def priority_demo(use_reserve: bool) -> Model:
    c = Create("Надходження", lambda job: funrand.exp(1.0))
    main = Process("Основна", lambda job: funrand.exp(0.9), max_queue=2)
    reserve = Process("Резервна", lambda job: funrand.exp(0.9), max_queue=2)
    out = Dispose("Вихід")
    if use_reserve:
        c.set_priority([main, reserve])
    else:
        c.set_next(main)
    main.set_next(out)
    reserve.set_next(out)
    return Model([c, main, reserve, out])


def main() -> None:
    runs = replicate(benchmark, time=10_000, n=30)
    rows: list[BenchRow] = []
    print("Еталонна мережа, 30 прогонів по 10 000 од. часу:")
    print(f"{'СМО':6} {'черга':>18} {'еталон':>8} {'зайнятість':>18} {'еталон':>8}")
    for name, ref in ANALYTIC.items():
        q = metric(runs, name, "mean_queue")
        load = metric(runs, name, "mean_load")
        rows.append({"name": name, "queue": q, "load": load, "ref": ref})
        print(
            f"{name:6} {fmt(q, 4):>18} {ref['mean_queue']:>8}"
            f" {fmt(load, 4):>18} {ref['mean_load']:>8}"
        )

    demo = {}
    for use_reserve in (False, True):
        r = replicate(lambda u=use_reserve: priority_demo(u), time=10_000, n=30)
        key = "з резервною" if use_reserve else "без резервної"
        demo[key] = {
            "p_failure": metric(r, "Основна", "p_failure"),
            "to_reserve": metric(r, "Резервна", "arrivals"),
            "arrivals": metric(r, "Основна", "arrivals"),
            "lost": summary([x["failed"] / x["created"] for x in r]),
        }
        print(f"Маршрут за пріоритетом, {key}: частка втрачених {fmt(demo[key]['lost'], 4)}")

    save_json("task1.json", {"benchmark": rows, "priority": demo})

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    x = np.arange(len(rows))
    for ax, key, ref_key, title in (
        (axes[0], "queue", "mean_queue", "середня довжина черги"),
        (axes[1], "load", "mean_load", "середня зайнятість пристроїв"),
    ):
        ax.bar(
            x - 0.2,
            [r[key]["mean"] for r in rows],
            0.4,
            yerr=[r[key]["half"] for r in rows],
            label="імітація",
            capsize=3,
        )
        ax.bar(x + 0.2, [r["ref"][ref_key] for r in rows], 0.4, label="аналітичний розрахунок")
        ax.set_xticks(x, [r["name"] for r in rows])
        ax.set_title(title)
        ax.legend()
    save_fig(fig, "01_benchmark.png")


if __name__ == "__main__":
    main()
```

## А.6. Модуль task2_bank.py

Завдання 2: банк для автомобілістів – дві каси з окремими смугами.

```python
"""Завдання 2: банк для автомобілістів – дві каси з окремими смугами."""

import funrand
import matplotlib.pyplot as plt
from elements import Create, Dispose, Job, Process
from experiment import fmt, metric, replicate, save_fig, save_json, summary
from model import Model

LANE_LIMIT = 3  # машин у черзі на смузі, без тієї, що обслуговується
TIME = 1000.0


def cars(lane: Process) -> int:
    return len(lane.queue) + lane.state


def switch_lanes(model: Model, lanes: list[Process]) -> None:
    a, b = lanes
    while abs(len(a.queue) - len(b.queue)) >= 2:
        longer, shorter = (a, b) if len(a.queue) > len(b.queue) else (b, a)
        shorter.queue.append(longer.queue.pop())
        model.counters["lane_changes"] += 1


def build(trace: list | None = None, initial: bool = True) -> Model:
    lanes = [
        Process(f"Каса {i}", lambda job: funrand.exp(0.3), max_queue=LANE_LIMIT) for i in (1, 2)
    ]
    out = Dispose("Виїзд")
    arrivals = Create("Прибуття", lambda job: funrand.exp(0.5), first=0.1)
    # При рівній кількості машин min віддає першу смугу.
    arrivals.router = lambda job: min(lanes, key=cars)
    for lane in lanes:
        lane.set_next(out)
        if not initial:
            continue
        lane.preload(
            busy=[(Job(0.0), max(0.0, funrand.norm(1.0, 0.3)))], queue=[Job(0.0), Job(0.0)]
        )

    def on_event(model: Model) -> None:
        switch_lanes(model, lanes)
        if trace is not None:
            trace.append((model.tcurr, cars(lanes[0]), cars(lanes[1])))

    return Model([arrivals, *lanes, out], on_event=on_event)


def main() -> None:
    runs = replicate(build, TIME, n=30)
    results = {
        "load_1": metric(runs, "Каса 1", "mean_load"),
        "load_2": metric(runs, "Каса 2", "mean_load"),
        "mean_in_bank": summary([r["mean_in_system"] for r in runs]),
        "exit_interval": metric(runs, "Виїзд", "mean_exit_interval"),
        "time_in_bank": metric(runs, "Виїзд", "mean_time"),
        "queue_1": metric(runs, "Каса 1", "mean_queue"),
        "queue_2": metric(runs, "Каса 2", "mean_queue"),
        "refused_pct": summary([100 * r["failed"] / r["created"] for r in runs]),
        "lane_changes": summary([r["counters"].get("lane_changes", 0) for r in runs]),
    }
    labels = {
        "load_1": "1) завантаження касира 1",
        "load_2": "1) завантаження касира 2",
        "mean_in_bank": "2) середнє число клієнтів у банку",
        "exit_interval": "3) середній інтервал між від'їздами",
        "time_in_bank": "4) середній час перебування в банку",
        "queue_1": "5) середня черга на смузі 1",
        "queue_2": "5) середня черга на смузі 2",
        "refused_pct": "6) відмовлено в обслуговуванні, %",
        "lane_changes": f"7) змін смуги за {TIME:.0f} од. часу",
    }
    print(f"Банк, 30 прогонів по {TIME:.0f} од. часу:")
    for key, value in results.items():
        print(f"  {labels[key]:42} {fmt(value)}")

    horizons = [5, 10, 20, 50, 100, 300, 1000]
    transient = {
        label: [
            summary(
                [
                    r["mean_in_system"]
                    for r in replicate(lambda init=init: build(initial=init), h, n=30)
                ]
            )
            for h in horizons
        ]
        for label, init in (("заданий початковий стан", True), ("порожній банк", False))
    }
    save_json(
        "task2.json",
        {
            "time": TIME,
            "results": results,
            "labels": labels,
            "horizons": horizons,
            "transient": transient,
        },
    )
    fig, ax = plt.subplots(figsize=(8, 3.4))
    for label, values in transient.items():
        ax.errorbar(
            horizons,
            [v["mean"] for v in values],
            yerr=[v["half"] for v in values],
            marker="o",
            capsize=3,
            label=label,
        )
    ax.set_xscale("log")
    ax.set_xlabel("тривалість прогону, од. часу")
    ax.set_ylabel("середнє число клієнтів у банку")
    ax.legend()
    save_fig(fig, "04_bank_initial_state.png")

    trace: list = []
    funrand.seed(1)
    build(trace).simulate(15.0)
    t, n1, n2 = zip(*trace, strict=True)
    fig, ax = plt.subplots(figsize=(9, 3.2))
    ax.step(t, n1, where="post", label="смуга 1")
    ax.step(t, n2, where="post", label="смуга 2", alpha=0.8)
    ax.set_xlabel("модельний час")
    ax.set_ylabel("машин на смузі")
    ax.set_yticks(range(LANE_LIMIT + 2))
    ax.legend()
    save_fig(fig, "02_bank_lanes.png")


if __name__ == "__main__":
    main()
```

## А.7. Модуль task3_hospital.py

Завдання 3: приймальне відділення лікарні та лабораторія, час у хвилинах.

```python
"""Завдання 3: приймальне відділення лікарні та лабораторія, час у хвилинах."""

import funrand
import matplotlib.pyplot as plt
import numpy as np
from elements import Create, Dispose, Job, Process
from experiment import fmt, metric, replicate, save_fig, save_json, summary
from model import Model

TIME = 50_000.0
TYPES = [1, 2, 3]
FREQ = [0.5, 0.1, 0.4]
REGISTRATION = {1: 15.0, 2: 40.0, 3: 30.0}


def new_patient(t: float) -> Job:
    kind = funrand.choice(TYPES, FREQ)
    return Job(t, type=kind, origin=kind)


def build() -> Model:
    arrivals = Create("Надходження", lambda job: funrand.exp(15.0), new_job=new_patient)
    # Закон часу реєстрації не заданий, лише середнє – беремо експоненційний.
    reception = Process(
        "Приймальне",
        lambda job: funrand.exp(REGISTRATION[job.type]),
        channels=2,
        priority=lambda job: 0 if job.type == 1 else 1,
    )
    escort = Process("Супровід у палату", lambda job: funrand.unif(3.0, 8.0), channels=3)
    ward = Dispose("Палата")
    to_lab = Process("Перехід у лабораторію", lambda job: funrand.unif(2.0, 5.0), channels=None)
    registry = Process("Реєстратура лабораторії", lambda job: funrand.erlang(4.5, 3))
    lab = Process("Лаборанти", lambda job: funrand.erlang(4.0, 2), channels=2)
    from_lab = Process("Перехід у приймальне", lambda job: funrand.unif(2.0, 5.0), channels=None)
    lab_exit = Dispose("Вихід з лабораторії")

    def after_lab(job: Job) -> Process | Dispose:
        if job.origin == 3:
            return lab_exit
        job.type = 1
        return from_lab

    arrivals.set_next(reception)
    reception.router = lambda job: escort if job.type == 1 else to_lab
    escort.set_next(ward)
    to_lab.set_next(registry)
    registry.set_next(lab)
    lab.router = after_lab
    from_lab.set_next(reception)
    return Model([arrivals, reception, escort, ward, to_lab, registry, lab, from_lab, lab_exit])


def main() -> None:
    runs = replicate(build, TIME, n=30)
    by_type = {
        1: [r["elements"]["Палата"]["mean_time_by_type"][1] for r in runs],
        2: [r["elements"]["Палата"]["mean_time_by_type"][2] for r in runs],
        3: [r["elements"]["Вихід з лабораторії"]["mean_time_by_type"][3] for r in runs],
    }

    results = {
        "time_type_1": summary(by_type[1]),
        "time_type_2": summary(by_type[2]),
        "time_type_3": summary(by_type[3]),
        "lab_interarrival": metric(runs, "Реєстратура лабораторії", "mean_interarrival"),
    }
    loads = {
        name: metric(runs, name, "mean_load")
        for name in ("Приймальне", "Супровід у палату", "Реєстратура лабораторії", "Лаборанти")
    }
    queues = {
        name: metric(runs, name, "mean_queue")
        for name in ("Приймальне", "Супровід у палату", "Реєстратура лабораторії", "Лаборанти")
    }
    print(f"Лікарня, 30 прогонів по {TIME:.0f} хв:")
    for k in (1, 2, 3):
        print(f"  час у системі, тип {k}:               {fmt(results[f'time_type_{k}'], 2)} хв")
    print(f"  інтервал між прибуттями в лабораторію: {fmt(results['lab_interarrival'], 2)} хв")
    for name in loads:
        print(f"  {name:26} зайнято каналів {fmt(loads[name])}, черга {fmt(queues[name])}")
    save_json("task3.json", {"time": TIME, "results": results, "loads": loads, "queues": queues})

    fig, ax = plt.subplots(figsize=(7, 3.4))
    x = np.arange(3)
    ax.bar(
        x,
        [results[f"time_type_{k}"]["mean"] for k in (1, 2, 3)],
        yerr=[results[f"time_type_{k}"]["half"] for k in (1, 2, 3)],
        capsize=4,
        color=["#4c78a8", "#f58518", "#54a24b"],
    )
    ax.set_xticks(
        x, ["тип 1\n(у палату)", "тип 2\n(лабораторія → палата)", "тип 3\n(лише обстеження)"]
    )
    ax.set_ylabel("середній час у системі, хв")
    save_fig(fig, "03_hospital_time.png")


if __name__ == "__main__":
    main()
```
