sayac = {}
for i in range(2000000):
    k = f"k{i % 1000}"
    sayac[k] = sayac.get(k, 0) + len(k)
print(len(sayac), sayac["k7"], sum(sayac.values()))
