def topla(n):
    return lambda x: x + n
fs = [topla(i) for i in range(50)]
t = 0
for tur in range(60000):
    for f in fs:
        t = f(t) % 1000003
print(t, sum(list(map(fs[3], list(range(500000))))))
