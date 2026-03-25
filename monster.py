"""モンスター定義、ASCIIアート"""

import random

ASCII_ART = {
    "スライム": [
        "      ／￣￣＼      ",
        "    ／        ＼    ",
        "   |   ●    ●  |   ",
        "   |      ▽     |   ",
        "    ＼          ／   ",
        "     ￣＼＿／￣      ",
        "    ～～～～～～～    ",
    ],
    "ドラキー": [
        "   ＼＼          ／／   ",
        "     ＼＼  ▲▲  ／／     ",
        "       ＼＼    ／／      ",
        "        | ●● |         ",
        "        |  ▽  |         ",
        "         ＼  ／          ",
        "          ＼／           ",
    ],
    "がいこつ": [
        "      ┌───┐      ",
        "      │●_●│      ",
        "      └─┬─┘      ",
        "     ┌──┼──┐     ",
        "     │  │  │     ",
        "     └──┼──┘     ",
        "       ┌┴┐       ",
        "       │ │       ",
        "      ┌┘ └┐      ",
    ],
    "まほうつかい": [
        "       ▲          ",
        "      ╱  ╲         ",
        "     ╱ ●● ╲        ",
        "    ╱  ──  ╲       ",
        "    ￣|    |￣     ",
        "      | ┃  |       ",
        "      |    |  ━━━  ",
        "     ╱ ╲  ╱ ╲      ",
    ],
    "ドラゴン": [
        "           ▲▲▲         ",
        "        ╱￣    ￣╲      ",
        "     ╱╱   ◆    ◆  ╲╲   ",
        "    ╱╱    ────     ╲╲  ",
        "   │  ╱￣￣￣￣￣╲   │  ",
        "   │ │           │  │  ",
        " ～～│           │～～ ",
        "     │    ＿＿    │    ",
        "     ╲╲         ╱╱    ",
        "       ╲╲＿＿＿╱╱     ",
    ],
}


class Monster:
    def __init__(self, name, hp, atk, defense, spd, exp, gold,
                 attack_interval=4.0, is_boss=False):
        self.name = name
        self.hp = hp
        self.max_hp = hp
        self.atk = atk
        self.defense = defense
        self.spd = spd
        self.exp = exp
        self.gold = gold
        self.attack_interval = attack_interval  # 攻撃間隔（秒）
        self.is_boss = is_boss

    def get_art(self):
        return ASCII_ART.get(self.name, ["  ???  "])

    def choose_action(self):
        """行動を選択して (action_name, damage_or_none) を返す"""
        return ("attack", None)

    def is_alive(self):
        return self.hp > 0


class Slime(Monster):
    def __init__(self):
        super().__init__("スライム", 8, 6, 4, 3, 3, 2,
                         attack_interval=5.0)


class Dracky(Monster):
    def __init__(self):
        super().__init__("ドラキー", 12, 9, 3, 7, 5, 4,
                         attack_interval=3.5)


class Skeleton(Monster):
    def __init__(self):
        super().__init__("がいこつ", 20, 14, 8, 5, 12, 10,
                         attack_interval=3.0)

    def choose_action(self):
        if random.randint(1, 8) == 1:
            return ("critical", None)
        return ("attack", None)


class Wizard(Monster):
    def __init__(self):
        super().__init__("まほうつかい", 18, 10, 6, 8, 15, 15,
                         attack_interval=2.5)

    def choose_action(self):
        if random.random() < 0.5:
            return ("mera", random.randint(10, 15))
        return ("attack", None)


class Dragon(Monster):
    def __init__(self):
        super().__init__("ドラゴン", 50, 22, 15, 6, 50, 100,
                         attack_interval=1.8, is_boss=True)

    def choose_action(self):
        if random.random() < 1 / 3:
            return ("breath", random.randint(20, 30))
        return ("attack", None)


ENCOUNTER_ORDER = [Slime, Dracky, Skeleton, Wizard, Dragon]
