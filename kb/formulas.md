# Формульник курсу

Кожна формула має посилання на сторінку з повним розбором.

## 1. Класична мережа Петрі

**Вхідні / вихідні позиції переходу** — [1.7 сл.10](pages/t17-l6/p009.md); словесне правило – [сл.9](pages/t17-l6/p008.md)

$$^{\bullet}T = \{P \in \mathbf{P} \mid (P,T) \in \mathbf{A}\}, \qquad
T^{\bullet} = \{P \in \mathbf{P} \mid (T,P) \in \mathbf{A}\}$$

**Умова запуску**

$$\forall P \in {}^{\bullet}T:\ \mathbf{M}_P \ge W_{P,T} \Rightarrow I(T)=1 \qquad
\exists P \in {}^{\bullet}T:\ \mathbf{M}_P < W_{P,T} \Rightarrow I(T)=0$$

**Запуск переходу** (два кроки, порядок важливий)

$$\forall P \in {}^{\bullet}T:\ \mathbf{M}'_P = \mathbf{M}_P - W_{P,T}
\qquad
\forall P \in T^{\bullet}:\ \mathbf{M}''_P = \mathbf{M}'_P + W_{T,P}$$

> На слайді (сл.10) у другому рядку теж стоїть $W_{P,T}$, але вихідна дуга – це $(T,P)$,
> тож її кратність $W_{T,P}$. Для позиції, що є одночасно вхідною і вихідною (петля),
> ці дві кратності різні.

## 2. Матричний опис — [1.9 сл.3–5](pages/t19-l9/p002.md)

$$\mathbf{a} = \mathbf{a}^{+} - \mathbf{a}^{-}
\qquad
\mathbf{M}' = \mathbf{M} + \mathbf{a}\cdot\mathbf{v}$$

**Фундаментальне рівняння станів базової мережі Петрі**

$$\boxed{\mathbf{M}_n = \mathbf{M}_0 + \mathbf{A}^{T}\cdot\mathbf{x}}$$

**Умова запуску в матричній формі:** $\forall i:\ \mathbf{M}_i \ge (\mathbf{a}^{-}\mathbf{v})_i$

## 3. Інваріанти — [1.9 сл.9, 20, 24](pages/t19-l9/p008.md)

| Інваріант | Рівняння | Властивість |
|---|---|---|
| **S- (P-)** | $\mathbf{a}^{T}\cdot\mathbf{w} = \mathbf{0}$, $w_i \in Z_{+}$ | **зберігання (консервативність)** |
| **T-** | $\mathbf{a}\cdot\mathbf{v} = \mathbf{0}$ | **циклічність** |

> Увага на транспонування — найчастіша помилка.

## 4. Стохастична мережа Петрі — [1.9 сл.2–17](pages/t19-l11/p001.md)

**Кортеж мережі**

$$N = (\mathbf{P}_N, \mathbf{T}_N, \mathbf{A}_N, \mathbf{W}_N, \mathbf{K}_N, \mathbf{I}_N, \mathbf{R}_N)$$

> Так на сл.2 Лекції 11 (тема 1.9). У Лекції 6 (тема 1.7) порядок інший і без індексів:
> $N=(\mathbf{P},\mathbf{T},\mathbf{A},\mathbf{W},\mathbf{K},\mathbf{R})$ без інформаційних дуг
> ([сл.36](pages/t17-l6/p035.md)) і $N=(\mathbf{P},\mathbf{T},\mathbf{A},\mathbf{W},\mathbf{I},\mathbf{K},\mathbf{R})$
> з ними ([сл.43](pages/t17-l6/p042.md)). Зміст однаковий: $\mathbf{I}\subseteq\mathbf{P}\times\mathbf{T}$,
> $\mathbf{W}:\mathbf{A}\cup\mathbf{I}\to\mathbb{N}$, $\mathbf{K}=\{(c_T,b_T)\}$ – пріоритет і ймовірність запуску,
> $\mathbf{R}:\mathbf{T}\to\mathbb{R}_+$ – затримки.

**Стан**

$$\mathbf{S}(t) = (\mathbf{M}(t),\ \mathbf{E}(t)), \qquad
E_T(t) = \{[E_T(t)]_q\},\quad E_T(t)=\{\infty\}\ \text{якщо подій немає}$$

**Момент найближчої події**

$$\tau_T(t) = \min_q [E_T(t)]_q, \qquad t_n = \min_T\Big(\min_q [E_T(t_{n-1})]_q\Big)$$

**Предикати**

| Предикат | Означення |
|---|---|
| $Y(T,t')$ | $\tau_T(t) = t'$ — час події настав ($D^{+}$) |
| $Z(T,t')$ | $\forall P \in {}^{\bullet}T:\ M_P^{+} \ge W_{P,T}$ — умова запуску |
| $X(T,t')$ | $T \in \Psi'(t')$ — вибраний після вирішення конфлікту |

$$\Psi(t') = \{T \mid Z(T,t')=1\}, \qquad
\Psi'(t') = \overline{\mathbf{T}_{\Psi}} \cup \widetilde{\mathbf{T}}_{\Psi}$$

**Вихід маркерів $D^{+}$**

$$M_P^{+}(t') = M_P(t) + \sum_{T \in {}^{\bullet}P} Y(T,t')\cdot W_{T,P}\cdot|s_T(t)|$$

**Вхід маркерів $D^{-}$**

$$M_P(t') = M_P^{+}(t') - \sum_{T \in P^{\bullet}\setminus P^{\circ}} W_{P,T}\cdot X(T,t')$$

$$E_T(t') = \begin{cases}\{t'+R_T\} & \tau_T = \infty\\ E_T^{+}(t')\cup\{t'+R_T\} & \tau_T < \infty\end{cases}$$

**Кратність запуску** $u_T(t')$

$$u_T(t') \le \min_{P \in {}^{\bullet}T}\left\{\frac{M_P^{+}(t')}{W_{P,T}}\right\}$$

**РІВНЯННЯ СТАНІВ** — [1.9 сл.11](pages/t19-l11/p010.md)

$$\boxed{\begin{cases}
t_n = \min\limits_{T}\tau_T(t_{n-1}),\ t_n \ge t_{n-1}\\
\mathbf{S}(t_1) = (D^{-})^m(\mathbf{S}(t_0))\\
\mathbf{S}(t_n) = (D^{-})^m\big(D^{+}(\mathbf{S}(t_{n-1}))\big)
\end{cases}}$$

$$m:\ \bigvee_T Z(T,t_n) = 0$$

## 5. Матричні рівняння стохастичної мережі — [1.9 сл.13–15](pages/t19-l11/p012.md)

**Вектор розширеного маркірування**

$$\boxed{\boldsymbol{\mu}(t) = \mathbf{M}(t) + \mathbf{a}^{+}\cdot\mathbf{v}(t)}$$

**Фундаментальні рівняння**

$$\boxed{\boldsymbol{\mu}(t_n) = \boldsymbol{\mu}(t_0) + \mathbf{a}\cdot\boldsymbol{\gamma}(t_n)}
\qquad
\boxed{\boldsymbol{\eta}(t_n) = -\mathbf{v}(t_n) + \mathbf{v}(t_0) + \boldsymbol{\gamma}(t_n)}$$

**Зведення до окремих випадків** — [1.9 сл.15](pages/t19-l11/p014.md)

| Умова | Результат |
|---|---|
| $R_T = 0$ | $\mathbf{M}_n = \mathbf{M}_0 + \mathbf{A}^{T}\mathbf{x}$ (базова мережа) |
| $R_T = const$ | $\mathbf{M}(n)-\mathbf{M}(0) = \mathbf{a}^{+}\boldsymbol{\eta}(n) - \mathbf{a}^{-}\boldsymbol{\gamma}(n)$ |
| $\mathbf{I} = \varnothing$ | $\Delta\mathbf{M} = \mathbf{a}\cdot\boldsymbol{\chi}(t_n)$ |

## 6. Петрі-об'єктна модель — [2.1](pages/t21-l14/p001.md)

$$Model = \bigcup_N O_N, \qquad O_N \xrightarrow{inherit} PetriSim$$

$$ModelNet = \bigcup_{\widetilde N}\widetilde N, \qquad
\widetilde{\mathbf{P}}_N = \bigcup_N({}^{\bullet}\mathbf{T}_N \cup \mathbf{T}_N^{\bullet})$$

**Рівняння станів** — [2.1 сл.5](pages/t21-l14/p004.md)

$$t_n = \min_N \tau_N, \qquad
\mathbf{S}(t_n) = \begin{pmatrix}(D^{-})^m(D^{+}(\widetilde{\mathbf{S}}_1(t_{n-1})))\\ \vdots\end{pmatrix}$$

**Фундаментальні рівняння** — та сама форма, що й для мережі:

$$\boldsymbol{\mu}(t_n) = \boldsymbol{\mu}(t_0) + \mathbf{a}\cdot\boldsymbol{\gamma}(t_n)$$

## 7. Обчислювальна складність

| Модель | Оцінка | Джерело |
|---|---|---|
| базова (СМО) | $O(v\cdot timeMod\cdot k)$ | [1.6 сл.7](pages/t16-l6/p006.md) |
| стохастична мережа Петрі | $O\big(V^2\|\mathbf{T}\|\cdot time\cdot(\|\mathbf{T}\| + K^2(\|\mathbf{T}\|) + K(\|\mathbf{T}\|))\big)$ | [2.1 сл.10](pages/t21-l14/p009.md) |
| Петрі-об'єктна модель | $O\big(V^2\|\mathbf{T}\|\cdot time\cdot(\|\mathbf{T}\|/q + K^2(\|\mathbf{T}\|/q) + K(\|\mathbf{T}\|/q) + q^2 + q)\big)$ | [2.1 сл.10](pages/t21-l14/p009.md) |

$V$ — середня кількість активних каналів, $K$ — середня кількість
конфліктних переходів, $q$ — кількість об'єктів.

## 8. Вихідні характеристики моделей

**Середнє, зважене за часом** (універсальна форма)

$$\bar{X} = \frac{\sum\limits_{k=1}^{n} x_k \cdot \Delta t_k}{T_{sim}}, \qquad T_{sim} = \sum\Delta t_k$$

| Характеристика | Формула | Джерело |
|---|---|---|
| середня довжина черги | $Q = \dfrac{\sum q_k \Delta t_k}{T_{sim}}$, $q_k$ – маркування позиції-черги | [1.7 сл.13](pages/t17-l7/p012.md); практикум 5, с. 21 |
| середній час очікування | $W = \dfrac{\sum M_{queue}\Delta t_k}{N}$, $N$ – скільки вийшло з черги (лічильник запусків переходу-виходу) | [1.7 сл.28](pages/t17-l7/p027.md); практикум 5, с. 21 |
| частка відмов (пропущених секцій, невдоволеного попиту) | $P = \dfrac{N_0}{N_0+N_1}$, $N_0$ – невдалі, $N_1$ – вдалі події | [1.7 сл.13](pages/t17-l7/p012.md), [сл.35](pages/t17-l7/p034.md) |
| середнє завантаження ресурсу | $L = n - \dfrac{\sum M_{free}\Delta t_k}{T_{sim}}$, $n$ – початкове маркування позиції вільного ресурсу, $M_{free}$ – її поточне маркування | [1.7 сл.20](pages/t17-l7/p019.md) (на слайді $n=3$ і $n=2$; у підписі до $M_{big}$ помилка – [source-errors](source-errors.md)) |
| середній запас | $Y = \dfrac{\sum y_k\Delta t_k}{T_{sim}}$ | [1.7 сл.35](pages/t17-l7/p034.md) |
| виручка | $M_{profit} - M_{loss}$ | [1.7 сл.28](pages/t17-l7/p027.md) |
| середній час перебування в мережі МО | $T_{net} = \dfrac{\sum (t - t_{enter})}{N_{serv}}$ | підручник ф. 5.24, с. 176; [qs-universal-algorithm](reference/qs-universal-algorithm.md#статистика) |
| середнє завантаження пристрою | $R = \dfrac{\sum R_i \Delta t_i}{T_{mod}}$, $R_i\in\{0,1\}$ | підручник ф. 5.25, с. 177 |

> $Q$ і $W$ мають **той самий чисельник**, різні знаменники (формула Літтла).

## 9. Факторний експеримент — [4.1](reference/factorial-experiment.md)

**Нормалізація**

$$x_i = \frac{X_i - X_{i0}}{\Delta_i},\quad
X_{i0} = \frac{X_{i\max}+X_{i\min}}{2},\quad
\Delta_i = \frac{X_{i\max}-X_{i\min}}{2}$$

**Коефіцієнти регресії**

$$\boxed{b_k = \frac{\sum_i y_i x_{ik}}{N}}$$

**Кількість прогонів**

| Метод | Формула |
|---|---|
| нерівність Чебишева | $p = \dfrac{\sigma^2}{\varepsilon^2(1-\beta)}$ |
| ЦГТ | $p = \dfrac{\sigma^2 t_\varphi^2}{\varepsilon^2}$ |

**Статистична обробка**

| Крок | Формула | Критерій |
|---|---|---|
| середні / дисперсії | $y_j = \frac1p\sum y_{ji}$, $D_j = \frac{1}{p-1}\sum(y_{ji}-y_j)^2$ | |
| однорідність | $G = D_{\max}/D_\Sigma$ | **Кочрена**, $G<G_{кр}$ |
| значущість | $t_j = \|b_j\|\sqrt{Np/D}$ | **Стьюдента**, $t_j>t_{кр}$ |
| адекватність | $D_{ад} = \frac{1}{N-d}\sum(y_i-y_i^{рег})^2$, $F = D_{ад}/D$ | **Фішера**, $F<F_{кр}$, $F_{кр}=qF(0{,}95;\,N-d;\,N(p-1))$ (source-errors № 70) |

**Дисперсійний аналіз**

$$y_{ij} = \bar{y} + \delta_j + \varepsilon_{ij}, \qquad
F = \frac{d_{факт}}{d_{залиш}}$$

$$d_{факт} = p\sum_j(\bar{y}_j-\bar{y})^2, \qquad
d_{залиш} = \frac{\sum(y_{i1}-\bar{y}_1)^2+\sum(y_{i2}-\bar{y}_2)^2}{2(p-1)}$$

> $F > F_{кр}$ → вплив фактора **значимий**.
> (Увага: у перевірці **адекватності** висновок протилежний — там хочемо $F < F_{кр}$.)

## 10. Генерування випадкових величин – підручник, розд. 5.1

$\zeta \sim U(0;1)$, нуль відкидається ($\ln 0 = -\infty$).

| Закон | Формула | Джерело |
|---|---|---|
| експоненційний, середнє $m = 1/\lambda$ | $r = -m\ln\zeta$ | ф. 5.11, с. 159 |
| дискретний $a_1..a_n$ з $p_1..p_n$ | $r=a_j$, якщо $\sum_{i<j}p_i < \zeta \le \sum_{i\le j}p_i$ | ф. 5.12, с. 160 |
| емпіричний (табличний метод) | $r = x_{i-1} + \dfrac{x_i - x_{i-1}}{a_i - a_{i-1}}(\zeta - a_{i-1})$, $a_{i-1} < \zeta \le a_i$ | ф. 5.14, с. 160 |
| нормальний $N(a;\sigma)$ | $\alpha_i = 2\zeta_i - 1$; якщо $s=\alpha_1^2+\alpha_2^2 \le 1$: $\gamma_i = \alpha_i\sqrt{-2\ln s / s}$; $r = a + \sigma\gamma$ | ф. 5.15–5.18, с. 161–162 |
| **Ерланга** порядку $k$ | $r = -\dfrac{1}{k\mu}\sum_{i=1}^{k}\ln\zeta_i$ – середнє $1/\mu$; через середнє $m$: $r = -\dfrac{m}{k}\sum_{i=1}^{k}\ln\zeta_i$ | ф. 5.19, с. 162 |

> Ерланг – сума $k$ експоненційних величин з однаковим параметром. Щільність –
> у [source-errors](source-errors.md) (№ 38: у таблиці практикуму 1 вона надрукована
> хибно).
