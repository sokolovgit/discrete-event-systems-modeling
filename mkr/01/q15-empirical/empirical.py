import random

x = [0, 4, 8, 12]
a = [0, 0.5, 0.85, 1.0]


def empirical():
    z = random.random()
    for i in range(1, len(a)):
        if z <= a[i]:
            return x[i - 1] + (x[i] - x[i - 1]) / (a[i] - a[i - 1]) * (z - a[i - 1])
