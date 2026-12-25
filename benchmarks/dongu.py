def f(n):
    s = 0
    for i in range(n):
        if i % 3 == 0 or i % 5 == 0:
            s += i * 2 % 7
    return s
print(f(8000000))
