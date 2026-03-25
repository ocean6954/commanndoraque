"""バトルエンジン、ダメージ計算"""

import random


def calc_attack_damage(atk, defense):
    """通常攻撃のダメージ計算"""
    base = (atk // 2) - (defense // 4)
    damage = base + random.randint(-2, 2)
    return max(1, damage)


def calc_critical_damage(atk):
    """会心の一撃（DEF無視）"""
    return max(1, atk)


def calc_monster_critical_damage(atk):
    """痛恨の一撃（DEF無視、ATK×1.5）"""
    return max(1, int(atk * 1.5))


def check_critical():
    """会心の一撃判定 (1/32)"""
    return random.randint(1, 32) == 1


def calc_flee_chance(player_spd, enemy_spd):
    """逃走成功率"""
    chance = 50 + (player_spd - enemy_spd) * 5
    return max(0, min(100, chance))


def can_flee(monster):
    """逃走可能かどうか"""
    return not monster.is_boss


class BattleEngine:
    """1回の戦闘を管理する"""

    def __init__(self, player, monster):
        self.player = player
        self.monster = monster
        self.player.defending = False
        self.messages = []

    def execute_player_attack(self):
        """プレイヤーの通常攻撃"""
        msgs = []
        if check_critical():
            damage = calc_critical_damage(self.player.atk)
            msgs.append(("critical", f"{self.player.name} の かいしんのいちげき！"))
            msgs.append(("critical", f"{self.monster.name} に {damage} のダメージ！"))
        else:
            damage = calc_attack_damage(self.player.atk, self.monster.defense)
            msgs.append(("normal", f"{self.player.name} の こうげき！"))
            msgs.append(("normal", f"{self.monster.name} に {damage} のダメージ！"))
        self.monster.hp = max(0, self.monster.hp - damage)
        return msgs

    def execute_player_spell(self, spell_name):
        """プレイヤーの呪文"""
        from player import SPELLS

        info = SPELLS[spell_name]
        msgs = []
        value = self.player.cast_spell(spell_name)

        msgs.append(("normal", f"{self.player.name} は {spell_name} を となえた！"))

        if info["type"] == "heal":
            old_hp = self.player.hp
            self.player.hp = min(self.player.max_hp, self.player.hp + value)
            healed = self.player.hp - old_hp
            msgs.append(("normal", f"HPが {healed} かいふくした！"))
        elif info["type"] == "fire":
            self.monster.hp = max(0, self.monster.hp - value)
            msgs.append(("normal", f"{self.monster.name} に {value} のダメージ！"))

        return msgs

    def execute_player_chant(self, chant_name, full_chant=False):
        """プレイヤーの詠唱コマンド（:入力による特殊技）
        full_chant=True の場合、MP消費なし（フル詠唱のご褒美）"""
        import random
        from player import CHANT_COMMANDS

        info = CHANT_COMMANDS[chant_name]
        msgs = []

        if full_chant:
            msgs.append(("critical", f"「{info['incantation']}」"))
            msgs.append(("critical", f"ちからが ことばに こたえた！ {chant_name}！"))
        else:
            msgs.append(("critical", f"{self.player.name} は 詠唱した… 「{chant_name}」！"))
        msgs.append(("critical", info["chant_msg"]))

        if info["type"] in ("slash", "fire"):
            if full_chant:
                value = random.randint(info["min"], info["max"])
            else:
                value = self.player.cast_chant(chant_name)
            self.monster.hp = max(0, self.monster.hp - value)
            msgs.append(("critical", f"{self.monster.name} に {value} の だいダメージ！"))

        elif info["type"] == "fullheal":
            if not full_chant:
                self.player.cast_chant(chant_name)
            self.player.hp = self.player.max_hp
            msgs.append(("normal", f"HPが かんぜんに かいふくした！"))

        elif info["type"] == "random":
            if not full_chant:
                self.player.cast_chant(chant_name)
            roll = random.randint(1, 5)
            if roll == 1:
                # 大ダメージ
                damage = random.randint(30, 60)
                self.monster.hp = max(0, self.monster.hp - damage)
                msgs.append(("critical", f"いかずちが おちた！ {self.monster.name} に {damage} のダメージ！"))
            elif roll == 2:
                # 全回復
                self.player.hp = self.player.max_hp
                self.player.mp = self.player.max_mp
                msgs.append(("normal", "HP と MP が かんぜんに かいふくした！"))
            elif roll == 3:
                # 自爆ダメージ
                damage = random.randint(10, 20)
                self.player.hp = max(1, self.player.hp - damage)
                msgs.append(("critical", f"じぶんに {damage} のダメージ！ …しまった！"))
            elif roll == 4:
                # 敵の防御力を0に
                self.monster.defense = 0
                msgs.append(("normal", f"{self.monster.name} の ぼうぎょりょくが さがった！"))
            else:
                # 何も起きない
                msgs.append(("normal", "しかし なにも おこらなかった！"))

        return msgs

    def execute_player_defend(self):
        """プレイヤーのぼうぎょ"""
        self.player.defending = True
        return [("normal", f"{self.player.name} は みをまもっている。")]

    def execute_flee(self):
        """逃走試行"""
        if not can_flee(self.monster):
            return False, [("normal", "しかし まわりこまれてしまった！")]

        chance = calc_flee_chance(self.player.spd, self.monster.spd)
        if random.randint(1, 100) <= chance:
            return True, [("normal", f"{self.player.name} は にげだした！")]
        else:
            return False, [("normal", "しかし まわりこめなかった！")]

    def execute_monster_action(self):
        """モンスターの行動"""
        action, value = self.monster.choose_action()
        msgs = []

        if action == "attack":
            defense = self.player.defense
            if self.player.defending:
                defense *= 2
            damage = calc_attack_damage(self.monster.atk, defense)
            msgs.append(("normal", f"{self.monster.name} の こうげき！"))
            msgs.append(("normal", f"{self.player.name} に {damage} のダメージ！"))
            self.player.hp = max(0, self.player.hp - damage)

        elif action == "critical":
            damage = calc_monster_critical_damage(self.monster.atk)
            if self.player.defending:
                damage = damage // 2
            msgs.append(("critical", f"{self.monster.name} の つうこんのいちげき！"))
            msgs.append(("critical", f"{self.player.name} に {damage} のダメージ！"))
            self.player.hp = max(0, self.player.hp - damage)

        elif action == "mera":
            damage = value
            msgs.append(("normal", f"{self.monster.name} は メラを となえた！"))
            msgs.append(("normal", f"{self.player.name} に {damage} のダメージ！"))
            self.player.hp = max(0, self.player.hp - damage)

        elif action == "breath":
            damage = value
            if self.player.defending:
                damage = damage // 2
            msgs.append(("normal", f"{self.monster.name} は はげしく ひをはいた！"))
            msgs.append(("normal", f"{self.player.name} に {damage} のダメージ！"))
            self.player.hp = max(0, self.player.hp - damage)

        return msgs

    def get_turn_order(self):
        """行動順を決定。素早さが同じならプレイヤー優先"""
        if self.player.spd >= self.monster.spd:
            return "player_first"
        else:
            return "monster_first"
