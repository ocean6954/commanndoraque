"""curses UI描画、入力処理"""

import curses
import time
import unicodedata

# カラーペア定数
COLOR_NORMAL = 1
COLOR_BORDER = 2
COLOR_CRITICAL = 3
COLOR_MENU_SELECTED = 4
COLOR_SPELL_DISABLED = 5
COLOR_TITLE = 6
COLOR_LEVEL_UP = 7
COLOR_GAUGE_SAFE = 8
COLOR_GAUGE_WARN = 9
COLOR_GAUGE_DANGER = 10

# レイアウト定数
MIN_COLS = 50
MIN_ROWS = 22
MSG_TYPE_SPEED = 0.03  # 1文字あたりの表示速度（秒）


def init_colors():
    """カラーペアの初期化"""
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(COLOR_NORMAL, curses.COLOR_WHITE, -1)
    curses.init_pair(COLOR_BORDER, curses.COLOR_CYAN, -1)
    curses.init_pair(COLOR_CRITICAL, curses.COLOR_YELLOW, -1)
    curses.init_pair(COLOR_MENU_SELECTED, curses.COLOR_BLACK, curses.COLOR_WHITE)
    curses.init_pair(COLOR_SPELL_DISABLED, curses.COLOR_RED, -1)
    curses.init_pair(COLOR_TITLE, curses.COLOR_YELLOW, -1)
    curses.init_pair(COLOR_LEVEL_UP, curses.COLOR_GREEN, -1)
    curses.init_pair(COLOR_GAUGE_SAFE, curses.COLOR_GREEN, -1)
    curses.init_pair(COLOR_GAUGE_WARN, curses.COLOR_YELLOW, -1)
    curses.init_pair(COLOR_GAUGE_DANGER, curses.COLOR_RED, -1)


def str_width(s):
    """文字列の表示幅を計算（全角=2, 半角=1）"""
    width = 0
    for ch in s:
        if unicodedata.east_asian_width(ch) in ("F", "W"):
            width += 2
        else:
            width += 1
    return width


def pad_to_width(s, target_width):
    """文字列を指定幅までスペースで埋める"""
    current = str_width(s)
    if current < target_width:
        s += " " * (target_width - current)
    return s


class GameUI:
    def __init__(self, stdscr):
        self.stdscr = stdscr
        self.stdscr.keypad(True)
        curses.curs_set(0)
        init_colors()
        self.height, self.width = stdscr.getmaxyx()

    def safe_addstr(self, y, x, text, attr=0):
        """画面範囲内に安全に文字列を描画"""
        if y < 0 or y >= self.height:
            return
        max_w = self.width - 1
        out = ""
        col = x
        for ch in text:
            cw = 2 if unicodedata.east_asian_width(ch) in ("F", "W") else 1
            if col + cw > max_w:
                break
            out += ch
            col += cw
        if x >= 0 and x < self.width and out:
            try:
                self.stdscr.addstr(y, x, out, attr)
            except curses.error:
                pass

    def draw_box(self, y, x, h, w):
        """ボックスを描画"""
        attr = curses.color_pair(COLOR_BORDER)
        self.safe_addstr(y, x, "┌" + "─" * (w - 2) + "┐", attr)
        for i in range(1, h - 1):
            self.safe_addstr(y + i, x, "│", attr)
            self.safe_addstr(y + i, x + w - 1, "│", attr)
        self.safe_addstr(y + h - 1, x, "└" + "─" * (w - 2) + "┘", attr)

    def draw_hline(self, y, x, w):
        """水平線を描画"""
        attr = curses.color_pair(COLOR_BORDER)
        self.safe_addstr(y, x, "├" + "─" * (w - 2) + "┤", attr)

    def draw_hline_split(self, y, x, w, split_x):
        """T字分割の水平線"""
        attr = curses.color_pair(COLOR_BORDER)
        left_w = split_x - x - 1
        right_w = w - left_w - 3
        self.safe_addstr(y, x, "├" + "─" * left_w + "┬" + "─" * right_w + "┤", attr)

    def draw_vline_segment(self, y_start, y_end, x):
        """垂直線の一部を描画"""
        attr = curses.color_pair(COLOR_BORDER)
        for y in range(y_start, y_end):
            self.safe_addstr(y, x, "│", attr)

    def draw_bottom_split(self, y, x, w, split_x):
        """下辺の分割線"""
        attr = curses.color_pair(COLOR_BORDER)
        left_w = split_x - x - 1
        right_w = w - left_w - 3
        self.safe_addstr(y, x, "└" + "─" * left_w + "┴" + "─" * right_w + "┘", attr)

    def clear_region(self, y, x, h, w):
        """指定領域をクリア"""
        blank = " " * w
        for i in range(h):
            self.safe_addstr(y + i, x, blank)

    # --- 攻撃ゲージ ---

    def draw_attack_gauge(self, monster, gauge_ratio):
        """モンスターの攻撃ゲージを描画（0.0〜1.0）"""
        W = self.width
        gauge_y = 8  # モンスターエリアの下部
        gauge_width = min(30, W - 10)
        gauge_x = max(1, (W - gauge_width - 8) // 2)

        # ラベル
        label = "NEXT:"
        self.safe_addstr(gauge_y, gauge_x, label, curses.color_pair(COLOR_NORMAL))

        bar_x = gauge_x + len(label) + 1
        filled = int(gauge_ratio * gauge_width)
        empty = gauge_width - filled

        # ゲージの色（溜まるほど危険色に）
        if gauge_ratio < 0.5:
            color = COLOR_GAUGE_SAFE
        elif gauge_ratio < 0.8:
            color = COLOR_GAUGE_WARN
        else:
            color = COLOR_GAUGE_DANGER

        bar = "█" * filled + "░" * empty
        self.safe_addstr(gauge_y, bar_x, bar, curses.color_pair(color))

    # --- 画面セクション描画 ---

    def draw_battle_screen(self, monster, player, msg_lines=None, gauge_ratio=0.0):
        """戦闘画面全体を描画"""
        self.stdscr.clear()
        self.height, self.width = self.stdscr.getmaxyx()
        W = self.width
        split_x = W // 2

        # 外枠上辺
        attr = curses.color_pair(COLOR_BORDER)
        self.safe_addstr(0, 0, "┌" + "─" * (W - 2) + "┐", attr)

        # 上段: モンスターエリア (行1-8)
        for i in range(1, 9):
            self.safe_addstr(i, 0, "│", attr)
            self.safe_addstr(i, W - 1, "│", attr)

        # モンスターASCIIアート
        art = monster.get_art()
        art_start_y = 1
        for i, line in enumerate(art):
            cx = max(1, (W - str_width(line)) // 2)
            if monster.hp > 0:
                self.safe_addstr(art_start_y + i, cx, line,
                                 curses.color_pair(COLOR_NORMAL))

        # モンスター情報
        info_y = art_start_y + min(len(art), 6)
        hp_text = f"{monster.name}  HP: {monster.hp}/{monster.max_hp}"
        cx = max(1, (W - str_width(hp_text)) // 2)
        self.safe_addstr(info_y, cx, hp_text, curses.color_pair(COLOR_NORMAL))

        # 攻撃ゲージ
        if monster.hp > 0:
            self.draw_attack_gauge(monster, gauge_ratio)

        # 中段区切り線
        self.draw_hline(9, 0, W)

        # 中段: メッセージエリア (行10-13)
        for i in range(10, 14):
            self.safe_addstr(i, 0, "│", attr)
            self.safe_addstr(i, W - 1, "│", attr)

        if msg_lines:
            for i, (msg_type, text) in enumerate(msg_lines[-4:]):
                color = COLOR_CRITICAL if msg_type == "critical" else COLOR_NORMAL
                self.safe_addstr(10 + i, 2, text, curses.color_pair(color))

        # 下段区切り線（分割付き）
        self.draw_hline_split(14, 0, W, split_x)

        # 下段: コマンド＆ステータス (行15-18)
        for i in range(15, 19):
            self.safe_addstr(i, 0, "│", attr)
            self.safe_addstr(i, split_x, "│", attr)
            self.safe_addstr(i, W - 1, "│", attr)

        # プレイヤーステータス（右下）
        self.safe_addstr(15, split_x + 2,
                         pad_to_width(f"{player.name}       Lv.{player.level}", W - split_x - 4),
                         curses.color_pair(COLOR_NORMAL))
        self.safe_addstr(16, split_x + 2,
                         pad_to_width(f"HP: {player.hp:3d}/{player.max_hp:3d}", W - split_x - 4),
                         curses.color_pair(COLOR_NORMAL))
        self.safe_addstr(17, split_x + 2,
                         pad_to_width(f"MP: {player.mp:3d}/{player.max_mp:3d}", W - split_x - 4),
                         curses.color_pair(COLOR_NORMAL))
        self.safe_addstr(18, split_x + 2,
                         pad_to_width(f"G:  {player.gold:5d}", W - split_x - 4),
                         curses.color_pair(COLOR_NORMAL))

        # 下辺（分割付き）
        self.draw_bottom_split(19, 0, W, split_x)

        self.stdscr.refresh()

    def draw_command_menu(self, cursor_row, cursor_col, commands=None):
        """コマンドメニューを描画"""
        W = self.width
        split_x = W // 2

        if commands is None:
            commands = [
                ["たたかう", "じゅもん"],
                ["ぼうぎょ", "にげる"],
            ]

        for r in range(2):
            for c in range(2):
                selected = (r == cursor_row and c == cursor_col)
                text = commands[r][c]
                x = 2 + c * ((split_x - 2) // 2)
                y = 15 + r
                col_width = (split_x - 2) // 2

                if selected:
                    self.safe_addstr(y, x, pad_to_width("", col_width))
                    self.safe_addstr(y, x, "▶",
                                     curses.color_pair(COLOR_CRITICAL) | curses.A_BOLD)
                    self.safe_addstr(y, x + 2, text,
                                     curses.color_pair(COLOR_NORMAL) | curses.A_BOLD)
                else:
                    display = "  " + text
                    self.safe_addstr(y, x, pad_to_width(display, col_width),
                                     curses.color_pair(COLOR_NORMAL))

        self.stdscr.refresh()

    def draw_spell_menu(self, spells, cursor_idx, player_mp):
        """呪文サブメニューを描画"""
        W = self.width
        split_x = W // 2

        for i in range(15, 19):
            self.safe_addstr(i, 1, " " * (split_x - 2))

        for i, (name, info) in enumerate(spells):
            if i >= 4:
                break
            selected = (i == cursor_idx)
            mp_text = f"MP{info['mp']}"
            text_part = f"{name} {mp_text}"
            col_width = split_x - 3

            if player_mp < info["mp"]:
                self.safe_addstr(15 + i, 2, pad_to_width("", col_width))
                if selected:
                    self.safe_addstr(15 + i, 2, "▶",
                                     curses.color_pair(COLOR_SPELL_DISABLED))
                else:
                    self.safe_addstr(15 + i, 2, "  ")
                self.safe_addstr(15 + i, 4, text_part,
                                 curses.color_pair(COLOR_SPELL_DISABLED))
            elif selected:
                self.safe_addstr(15 + i, 2, pad_to_width("", col_width))
                self.safe_addstr(15 + i, 2, "▶",
                                 curses.color_pair(COLOR_CRITICAL) | curses.A_BOLD)
                self.safe_addstr(15 + i, 4, text_part,
                                 curses.color_pair(COLOR_NORMAL) | curses.A_BOLD)
            else:
                display = "  " + text_part
                self.safe_addstr(15 + i, 2, pad_to_width(display, col_width),
                                 curses.color_pair(COLOR_NORMAL))

        self.stdscr.refresh()

    def typewriter_message(self, y, text, msg_type="normal"):
        """1文字ずつメッセージを表示"""
        W = self.width
        color = COLOR_CRITICAL if msg_type == "critical" else COLOR_NORMAL
        attr = curses.color_pair(color)

        col = 2
        for ch in text:
            cw = 2 if unicodedata.east_asian_width(ch) in ("F", "W") else 1
            if col + cw >= W - 1:
                break
            self.safe_addstr(y, col, ch, attr)
            col += cw
            self.stdscr.refresh()
            time.sleep(MSG_TYPE_SPEED)

    def show_messages_typewriter(self, messages):
        """メッセージリストをタイプライター演出で表示し、キー待ち（演出用）"""
        W = self.width

        for i in range(10, 14):
            self.safe_addstr(i, 1, " " * (W - 2))

        line_y = 10
        for i, (msg_type, text) in enumerate(messages):
            if line_y > 13:
                self.safe_addstr(13, W - 4, "▼", curses.color_pair(COLOR_NORMAL))
                self.stdscr.refresh()
                self.wait_for_confirm()
                for j in range(10, 14):
                    self.safe_addstr(j, 1, " " * (W - 2))
                line_y = 10

            self.typewriter_message(line_y, text, msg_type)
            line_y += 1

        self.safe_addstr(min(line_y, 13), W - 4, "▼", curses.color_pair(COLOR_NORMAL))
        self.stdscr.refresh()
        self.wait_for_confirm()

    def flash_monster(self, monster, times=3):
        """モンスターのASCIIアートを点滅"""
        W = self.width
        art = monster.get_art()
        art_start_y = 1

        for _ in range(times):
            for i, line in enumerate(art):
                cx = max(1, (W - str_width(line)) // 2)
                self.safe_addstr(art_start_y + i, cx, " " * str_width(line))
            self.stdscr.refresh()
            time.sleep(0.08)
            for i, line in enumerate(art):
                cx = max(1, (W - str_width(line)) // 2)
                self.safe_addstr(art_start_y + i, cx, line, curses.color_pair(COLOR_NORMAL))
            self.stdscr.refresh()
            time.sleep(0.08)

    def wait_for_confirm(self):
        """Enter/Space待ち（ブロッキング）"""
        self.stdscr.timeout(-1)
        while True:
            key = self.stdscr.getch()
            if key in (ord("\n"), ord(" "), curses.KEY_ENTER):
                return

    def get_menu_input_nonblocking(self):
        """ノンブロッキングでメニュー入力を取得。入力なしならNoneを返す"""
        key = self.stdscr.getch()
        if key == -1:
            return None
        if key == ord("h") or key == curses.KEY_LEFT:
            return ("left", key)
        elif key == ord("l") or key == curses.KEY_RIGHT:
            return ("right", key)
        elif key == ord("k") or key == curses.KEY_UP:
            return ("up", key)
        elif key == ord("j") or key == curses.KEY_DOWN:
            return ("down", key)
        elif key in (ord("\n"), ord(" "), curses.KEY_ENTER):
            return ("confirm", key)
        elif key in (27, ord("q")):
            return ("back", key)
        elif key == ord(":"):
            return ("colon", key)
        return ("unknown", key)

    def get_menu_input(self):
        """ブロッキングでメニュー入力を取得"""
        self.stdscr.timeout(-1)
        key = self.stdscr.getch()
        if key == ord("h") or key == curses.KEY_LEFT:
            return ("left", key)
        elif key == ord("l") or key == curses.KEY_RIGHT:
            return ("right", key)
        elif key == ord("k") or key == curses.KEY_UP:
            return ("up", key)
        elif key == ord("j") or key == curses.KEY_DOWN:
            return ("down", key)
        elif key in (ord("\n"), ord(" "), curses.KEY_ENTER):
            return ("confirm", key)
        elif key in (27, ord("q")):
            return ("back", key)
        elif key == ord(":"):
            return ("colon", key)
        return ("unknown", key)

    def draw_command_line(self, text):
        """画面最下行にvim風のコマンドラインを描画"""
        W = self.width
        y = 20
        self.safe_addstr(y, 0, " " * W)
        self.safe_addstr(y, 0, ":", curses.color_pair(COLOR_CRITICAL) | curses.A_BOLD)
        self.safe_addstr(y, 1, text, curses.color_pair(COLOR_NORMAL) | curses.A_BOLD)
        cursor_x = 1 + str_width(text)
        if cursor_x < W - 1:
            self.safe_addstr(y, cursor_x, " ",
                             curses.color_pair(COLOR_NORMAL) | curses.A_UNDERLINE)
        self.stdscr.refresh()

    def command_line_input(self):
        """vim風コマンドライン入力（ブロッキング）。Escでキャンセル(None)"""
        self.stdscr.timeout(-1)
        buf = ""
        while True:
            self.draw_command_line(buf)
            key = self.stdscr.getch()

            if key in (27,):
                W = self.width
                self.safe_addstr(20, 0, " " * W)
                self.stdscr.refresh()
                return None
            elif key in (ord("\n"), curses.KEY_ENTER):
                W = self.width
                self.safe_addstr(20, 0, " " * W)
                self.stdscr.refresh()
                return buf.strip()
            elif key in (curses.KEY_BACKSPACE, 127, 8):
                if buf:
                    buf = buf[:-1]
            elif 32 <= key <= 126:
                buf += chr(key)
            elif key >= 128:
                curses.ungetch(key)
                curses.raw()
                try:
                    b = bytes([key])
                    if key >= 0xC0:
                        if key < 0xE0:
                            remaining = 1
                        elif key < 0xF0:
                            remaining = 2
                        else:
                            remaining = 3
                        self.stdscr.getch()
                        b = bytes([key])
                        for _ in range(remaining):
                            next_byte = self.stdscr.getch()
                            b += bytes([next_byte])
                        try:
                            buf += b.decode("utf-8")
                        except UnicodeDecodeError:
                            pass
                    else:
                        self.stdscr.getch()
                finally:
                    curses.cbreak()

    def show_chant_help(self):
        """詠唱コマンドの一覧を表示（日本語・英語詠唱文付き）"""
        from player import CHANT_COMMANDS
        W = self.width

        entries = list(CHANT_COMMANDS.items())

        for name, info in entries:
            for i in range(10, 14):
                self.safe_addstr(i, 1, " " * (W - 2))

            header = f"{name}  MP{info['mp']}  Lv.{info['level']}"
            self.safe_addstr(10, 2, header,
                             curses.color_pair(COLOR_TITLE) | curses.A_BOLD)
            self.safe_addstr(11, 2, f" :{info['incantation']}",
                             curses.color_pair(COLOR_NORMAL))
            self.safe_addstr(12, 2, f" :{info['incantation_en']}",
                             curses.color_pair(COLOR_NORMAL))

            self.safe_addstr(13, W - 4, "▼", curses.color_pair(COLOR_NORMAL))
            self.stdscr.refresh()
            self.wait_for_confirm()

    def show_title_screen(self):
        """タイトル画面を表示"""
        self.stdscr.clear()
        self.stdscr.timeout(-1)
        W = self.width
        attr_title = curses.color_pair(COLOR_TITLE) | curses.A_BOLD
        attr_normal = curses.color_pair(COLOR_NORMAL)

        title_lines = [
            "＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊",
            "",
            "  ＤＱ ターミナルバトル",
            "",
            "＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊",
        ]

        start_y = self.height // 2 - 4
        for i, line in enumerate(title_lines):
            cx = max(0, (W - str_width(line)) // 2)
            self.safe_addstr(start_y + i, cx, line, attr_title)

        prompt = "Press Enter to Start"
        cx = max(0, (W - len(prompt)) // 2)
        self.safe_addstr(start_y + 7, cx, prompt, attr_normal)
        self.stdscr.refresh()
        self.wait_for_confirm()

    def show_game_over(self):
        """ゲームオーバー画面"""
        self.stdscr.clear()
        self.stdscr.timeout(-1)
        W = self.width
        attr = curses.color_pair(COLOR_CRITICAL) | curses.A_BOLD

        text = "＊ ゲームオーバー ＊"
        cx = max(0, (W - str_width(text)) // 2)
        self.safe_addstr(self.height // 2 - 1, cx, text, attr)

        sub = "Press Enter to return to title"
        cx2 = max(0, (W - len(sub)) // 2)
        self.safe_addstr(self.height // 2 + 1, cx2, sub, curses.color_pair(COLOR_NORMAL))
        self.stdscr.refresh()
        self.wait_for_confirm()

    def show_ending(self, player):
        """エンディング画面"""
        self.stdscr.clear()
        self.stdscr.timeout(-1)
        W = self.width
        attr_title = curses.color_pair(COLOR_LEVEL_UP) | curses.A_BOLD
        attr_normal = curses.color_pair(COLOR_NORMAL)

        lines = [
            "＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊",
            "",
            "  ドラゴン を たおした！",
            "",
            "  へいわが おとずれた！",
            "",
            "＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊",
        ]

        start_y = 3
        for i, line in enumerate(lines):
            cx = max(0, (W - str_width(line)) // 2)
            self.safe_addstr(start_y + i, cx, line, attr_title)

        stats_y = start_y + len(lines) + 2
        stats = [
            f"Lv. {player.level}",
            f"HP: {player.max_hp}  MP: {player.max_mp}",
            f"ATK: {player.atk}  DEF: {player.defense}  SPD: {player.spd}",
            f"Gold: {player.gold}",
        ]
        for i, s in enumerate(stats):
            cx = max(0, (W - str_width(s)) // 2)
            self.safe_addstr(stats_y + i, cx, s, attr_normal)

        prompt = "Press Enter"
        cx = max(0, (W - len(prompt)) // 2)
        self.safe_addstr(stats_y + len(stats) + 2, cx, prompt, attr_normal)
        self.stdscr.refresh()
        self.wait_for_confirm()

    def show_level_up(self, info):
        """レベルアップ演出"""
        self.stdscr.timeout(-1)
        messages = [
            ("level_up", f"レベルが あがった！ Lv.{info['level']} になった！"),
            ("normal", f"HP+{info['hp_up']} MP+{info['mp_up']} ATK+{info['atk_up']} DEF+{info['def_up']} SPD+{info['spd_up']}"),
        ]
        if info["event"]:
            messages.append(("level_up", f"{info['event']} を おぼえた！"))

        W = self.width
        for i in range(10, 14):
            self.safe_addstr(i, 1, " " * (W - 2))

        line_y = 10
        for msg_type, text in messages:
            color = COLOR_LEVEL_UP if msg_type == "level_up" else COLOR_NORMAL
            self.typewriter_message(line_y, text, msg_type if msg_type == "critical" else "normal")
            if msg_type == "level_up":
                self.safe_addstr(line_y, 2, text, curses.color_pair(COLOR_LEVEL_UP) | curses.A_BOLD)
            line_y += 1

        self.safe_addstr(min(line_y, 13), W - 4, "▼", curses.color_pair(COLOR_NORMAL))
        self.stdscr.refresh()
        self.wait_for_confirm()
