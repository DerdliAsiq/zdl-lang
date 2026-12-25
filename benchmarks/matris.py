def carp(a, b, n):
    c = []
    for i in range(n):
        satir = []
        for j in range(n):
            t = 0
            for k in range(n):
                t += a[i][k] * b[k][j]
            satir.append(t)
        c.append(satir)
    return c
n = 180
a = [[(i * j) % 10 for j in range(n)] for i in range(n)]
print(sum([sum(s) for s in carp(a, a, n)]))
