import random

INF = float("inf")
T_END = 100_000
MAX_IN_BANK = 8


def simulate():
    t_arrival = random.expovariate(1 / 3)
    op, t_op = 0.0, INF
    cash, t_cash = [0.0, 0.0], [INF, INF]
    q_op: list[float] = []
    q_cash: list[float] = []
    in_bank = refused = served = 0
    total_time = 0.0

    while True:
        t = min(t_arrival, t_op, *t_cash)
        if t > T_END:
            break
        if t == t_arrival:
            t_arrival = t + random.expovariate(1 / 3)
            if in_bank >= MAX_IN_BANK:
                refused += 1
            else:
                in_bank += 1
                q_op.append(t)
        elif t == t_op:
            q_cash.append(op)
            t_op = INF
        else:
            i = t_cash.index(t)
            client = cash[i]
            t_cash[i] = INF
            if random.random() < 0.15:
                q_op.append(client)
            else:
                in_bank -= 1
                served += 1
                total_time += t - client

        if t_op == INF and q_op:
            op = q_op.pop(0)
            t_op = t + random.uniform(1, 3)
        for i in range(2):
            if t_cash[i] == INF and q_cash:
                cash[i] = q_cash.pop(0)
                t_cash[i] = t + random.uniform(2, 10)

    return refused, total_time / served


refused, mean_time = simulate()
