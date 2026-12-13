import pyxel


def update():
    pass


def draw():
    pyxel.cls(1)
    pyxel.text(52, 57, "Santa vs Aliens", 7)


if __name__ == "__main__":
    pyxel.init(160, 120, title="Santa vs Aliens")
    pyxel.load("my_resource.pyxres")
    pyxel.run(update, draw)
