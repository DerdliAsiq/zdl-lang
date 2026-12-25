import math
class Nokta:
    def __init__(self, x, y):
        self.x = x
        self.y = y
    def __add__(self, o):
        return Nokta(self.x + o.x, self.y + o.y)
    def uzunluk(self):
        return math.sqrt(self.x * self.x + self.y * self.y)
p = Nokta(0, 0)
adim = Nokta(1, 2)
toplam = 0.0
for i in range(1500000):
    p = p + adim
    toplam += p.uzunluk()
print(f"{toplam:.3e}")
