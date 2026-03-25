"""プレイヤークラス、レベルアップ"""


SPELLS = {
    "ホイミ": {"mp": 3, "type": "heal", "min": 15, "max": 20, "level": 1},
    "メラ": {"mp": 2, "type": "fire", "min": 10, "max": 15, "level": 1},
    "ベギラマ": {"mp": 5, "type": "fire", "min": 20, "max": 30, "level": 3},
    "べホイミ": {"mp": 8, "type": "heal", "min": 40, "max": 60, "level": 4},
}

# コロン詠唱コマンド（:で入力するvim風の特殊技）
# incantation: プレイヤーが入力する詠唱文
# chant_msg: 発動時の演出メッセージ
CHANT_COMMANDS = {
    "ギガスラッシュ": {
        "mp": 15, "type": "slash", "min": 50, "max": 70, "level": 3,
        "incantation": "光よ 刃に宿りて 我に力を",
        "incantation_en": "O light dwell in my blade grant me power",
        "chant_msg": "いなずまの けんを ふりおろした！",
    },
    "メラゾーマ": {
        "mp": 10, "type": "fire", "min": 40, "max": 55, "level": 4,
        "incantation": "炎よ 怒りの焔となりて 全てを焼き尽くせ",
        "incantation_en": "O flame become the fire of wrath burn all to ash",
        "chant_msg": "すべてを やきつくす ほのおが うまれた！",
    },
    "ベホマ": {
        "mp": 12, "type": "fullheal", "level": 4,
        "incantation": "聖なる光よ この身を包みて 傷を癒せ",
        "incantation_en": "O holy light embrace this body heal all wounds",
        "chant_msg": "まばゆい ひかりが つつみこむ！",
    },
    "パルプンテ": {
        "mp": 5, "type": "random", "level": 2,
        "incantation": "混沌よ 理を乱して 世界を惑わせ",
        "incantation_en": "O chaos defy all reason confound the world",
        "chant_msg": "ふしぎなことが おこった！",
    },
}


def _normalize(text):
    """全角スペース→半角スペースに統一し、前後空白を除去"""
    return text.replace("　", " ").strip()


def match_chant(text):
    """入力テキストから詠唱コマンドを特定する。
    戻り値: (技名, フル詠唱か) または (None, False)
    フル詠唱 = 詠唱文をそのまま入力した場合。MP/Lv制限を無視できる。"""
    text = _normalize(text)
    text_lower = text.lower()
    # 技名の直接入力（ショートカット、フル詠唱ではない）
    if text in CHANT_COMMANDS:
        return text, False
    # 日本語詠唱文の完全一致 → フル詠唱
    for name, info in CHANT_COMMANDS.items():
        if text == _normalize(info["incantation"]):
            return name, True
    # 英語詠唱文の完全一致 → フル詠唱
    for name, info in CHANT_COMMANDS.items():
        if text_lower == info["incantation_en"].lower():
            return name, True
    # 日本語キーワードが全て含まれている → フル詠唱扱い
    for name, info in CHANT_COMMANDS.items():
        keywords = _normalize(info["incantation"]).split()
        if all(kw in text for kw in keywords):
            return name, True
    # 英語キーワードが全て含まれている → フル詠唱扱い
    for name, info in CHANT_COMMANDS.items():
        keywords = info["incantation_en"].lower().split()
        if all(kw in text_lower for kw in keywords):
            return name, True
    return None, False

# レベルアップテーブル: (累計EXP, HP+, MP+, ATK+, DEF+, SPD+, イベント)
LEVEL_TABLE = [
    (10, 6, 3, 2, 2, 1, None),
    (25, 7, 4, 3, 2, 2, "ベギラマ"),
    (50, 8, 5, 3, 3, 2, "べホイミ"),
    (100, 10, 5, 4, 3, 3, None),
]


class Player:
    def __init__(self):
        self.name = "ゆうしゃ"
        self.level = 1
        self.max_hp = 30
        self.hp = 30
        self.max_mp = 10
        self.mp = 10
        self.atk = 12
        self.defense = 8
        self.spd = 6
        self.exp = 0
        self.gold = 0
        self.defending = False

    def get_spells(self):
        """習得済みの呪文リストを返す"""
        return [
            (name, info)
            for name, info in SPELLS.items()
            if info["level"] <= self.level
        ]

    def can_cast(self, spell_name):
        """呪文を唱えられるか"""
        info = SPELLS.get(spell_name)
        if not info:
            return False
        return info["level"] <= self.level and self.mp >= info["mp"]

    def can_chant(self, chant_name):
        """詠唱コマンドを使えるか"""
        info = CHANT_COMMANDS.get(chant_name)
        if not info:
            return False
        return info["level"] <= self.level and self.mp >= info["mp"]

    def cast_spell(self, spell_name):
        """呪文を唱える。MPを消費し、効果値を返す"""
        import random

        info = SPELLS[spell_name]
        self.mp -= info["mp"]
        return random.randint(info["min"], info["max"])

    def cast_chant(self, chant_name):
        """詠唱コマンドを実行。MPを消費し、効果値を返す"""
        import random

        info = CHANT_COMMANDS[chant_name]
        self.mp -= info["mp"]
        if info["type"] in ("slash", "fire"):
            return random.randint(info["min"], info["max"])
        return 0

    def check_level_up(self):
        """レベルアップ判定。レベルアップ情報のリストを返す"""
        results = []
        while self.level - 1 < len(LEVEL_TABLE):
            idx = self.level - 1
            required_exp, hp_up, mp_up, atk_up, def_up, spd_up, event = LEVEL_TABLE[idx]
            if self.exp >= required_exp:
                self.level += 1
                self.max_hp += hp_up
                self.max_mp += mp_up
                self.atk += atk_up
                self.defense += def_up
                self.spd += spd_up
                self.hp = self.max_hp
                self.mp = self.max_mp
                results.append({
                    "level": self.level,
                    "hp_up": hp_up,
                    "mp_up": mp_up,
                    "atk_up": atk_up,
                    "def_up": def_up,
                    "spd_up": spd_up,
                    "event": event,
                })
            else:
                break
        return results

    def rest(self):
        """戦闘間の30%回復"""
        self.hp = min(self.max_hp, self.hp + int(self.max_hp * 0.3))
        self.mp = min(self.max_mp, self.mp + int(self.max_mp * 0.3))
