def elek(n):
    asal = [True] * (n + 1)
    i = 2
    while i * i <= n:
        if asal[i]:
            for j in range(i * i, n + 1, i):
                asal[j] = False
        i += 1
    return [k for k in range(2, n + 1) if asal[k]]
print(len(elek(4000000)))
