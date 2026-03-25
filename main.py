#!/usr/bin/env python3
"""DQターミナルバトル — エントリポイント、ゲームループ"""

import curses
import time

from player import Player, CHANT_COMMANDS, match_chant
from monster import ENCOUNTER_ORDER
from battle import BattleEngine
from ui import GameUI

# vim風イースターエッグ
VIM_EGGS = {
    "q!": "しかし ゆうしゃ は にげだせなかった！",
    "q": "しかし ゆうしゃ は にげだせなかった！",
    "wq": "ぼうけんのしょに きろくしました。",
    "w": "ぼうけんのしょに きろくしました。",
    "x": "ぼうけんのしょに きろくしました。",
    "set number": "もう じゅうぶん かぞえた。",
    "42": "それは せいめい うちゅう すべての こたえ。",
}

# メッセージログの最大保持数
MAX_MSG_LOG = 50


def run_battle(ui, player, monster_class):
    """リアルタイムバトル。"win", "lose", "flee" を返す"""
    monster = monster_class()
    engine = BattleEngine(player, monster)
    player.defending = False

    msg_log = [("normal", f"{monster.name} が あらわれた！")]

    # 敵の攻撃タイマー
    last_enemy_attack = time.time()
    enemy_timer_paused = False

    # メニュー状態
    menu_state = "command"  # "command", "spell"
    cursor_row, cursor_col = 0, 0
    spell_cursor = 0

    # 100msポーリング
    TICK_MS = 100
    ui.stdscr.timeout(TICK_MS)

    commands = [
        ["たたかう", "じゅもん"],
        ["ぼうぎょ", "にげる"],
    ]

    def pause_timer():
        nonlocal enemy_timer_paused
        enemy_timer_paused = True

    def resume_timer():
        nonlocal enemy_timer_paused, last_enemy_attack
        enemy_timer_paused = False
        last_enemy_attack = time.time()

    def add_msgs(msgs):
        msg_log.extend(msgs)
        if len(msg_log) > MAX_MSG_LOG:
            del msg_log[:len(msg_log) - MAX_MSG_LOG]

    def get_gauge_ratio():
        if enemy_timer_paused or not monster.is_alive():
            return 0.0
        elapsed = time.time() - last_enemy_attack
        return min(1.0, elapsed / monster.attack_interval)

    def redraw():
        ui.draw_battle_screen(monster, player, msg_log, get_gauge_ratio())
        if menu_state == "command":
            ui.draw_command_menu(cursor_row, cursor_col, commands)
        elif menu_state == "spell":
            spells = player.get_spells()
            ui.draw_spell_menu(spells, spell_cursor, player.mp)

    def do_enemy_attack():
        nonlocal last_enemy_attack
        msgs = engine.execute_monster_action()
        add_msgs(msgs)
        last_enemy_attack = time.time()

    def do_player_attack():
        msgs = engine.execute_player_attack()
        add_msgs(msgs)
        redraw()
        ui.flash_monster(monster)

    def do_player_spell(spell_name):
        msgs = engine.execute_player_spell(spell_name)
        add_msgs(msgs)
        redraw()
        if any("ダメージ" in m[1] for m in msgs):
            ui.flash_monster(monster)

    def do_player_chant(chant_name, full_chant):
        msgs = engine.execute_player_chant(chant_name, full_chant)
        add_msgs(msgs)
        redraw()
        if any("ダメージ" in m[1] for m in msgs):
            ui.flash_monster(monster, times=5)

    def do_player_defend():
        msgs = engine.execute_player_defend()
        add_msgs(msgs)

    def do_flee():
        """逃走処理。成功ならTrue"""
        fled, msgs = engine.execute_flee()
        add_msgs(msgs)
        return fled

    def handle_colon_input():
        """コロン詠唱コマンド処理。アクションを実行したらTrue"""
        nonlocal menu_state
        # タイマー一時停止（入力中は猶予を与える）
        pause_timer()
        ui.stdscr.timeout(-1)

        result = ui.command_line_input()
        ui.stdscr.timeout(TICK_MS)

        if result is None:
            resume_timer()
            return False

        chant_input = result

        # vim風イースターエッグ
        if chant_input in VIM_EGGS:
            add_msgs([("normal", VIM_EGGS[chant_input])])
            resume_timer()
            return False

        # :help
        if chant_input == "help":
            ui.show_chant_help()
            resume_timer()
            return False

        # 詠唱コマンド判定
        matched, is_full_chant = match_chant(chant_input)
        if matched:
            if not is_full_chant and not player.can_chant(matched):
                info = CHANT_COMMANDS[matched]
                if info["level"] > player.level:
                    add_msgs([("normal", "まだ その詠唱の ちからを あつかえない！")])
                else:
                    add_msgs([("normal", "MPが たりない！ ことばが むなしく ひびいた…")])
                resume_timer()
                return False
            do_player_chant(matched, is_full_chant)
            resume_timer()
            return True
        else:
            add_msgs([
                ("normal", f"「{chant_input}」…"),
                ("normal", "しかし なにも おこらなかった！"),
            ])
            resume_timer()
            return False

    # --- メインループ ---
    redraw()

    while True:
        now = time.time()

        # --- 敵の攻撃タイマーチェック ---
        if (not enemy_timer_paused
                and monster.is_alive()
                and now - last_enemy_attack >= monster.attack_interval):
            player.defending = False  # ぼうぎょは1回分のみ
            do_enemy_attack()
            if player.hp <= 0:
                redraw()
                time.sleep(0.5)
                ui.stdscr.timeout(-1)
                return "lose"
            redraw()

        # --- 画面更新（ゲージアニメーション） ---
        redraw()

        # --- 入力処理 ---
        inp = ui.get_menu_input_nonblocking()
        if inp is None:
            continue

        action, key = inp

        if menu_state == "command":
            if action == "left":
                cursor_col = max(0, cursor_col - 1)
            elif action == "right":
                cursor_col = min(1, cursor_col + 1)
            elif action == "up":
                cursor_row = max(0, cursor_row - 1)
            elif action == "down":
                cursor_row = min(1, cursor_row + 1)
            elif action == "colon":
                acted = handle_colon_input()
                if acted:
                    if monster.hp <= 0:
                        break
                    # 詠唱後、ぼうぎょ解除
                    player.defending = False
            elif action == "confirm":
                cmd = commands[cursor_row][cursor_col]

                if cmd == "たたかう":
                    player.defending = False
                    do_player_attack()
                    if monster.hp <= 0:
                        break

                elif cmd == "じゅもん":
                    spells = player.get_spells()
                    if spells:
                        menu_state = "spell"
                        spell_cursor = 0

                elif cmd == "ぼうぎょ":
                    do_player_defend()

                elif cmd == "にげる":
                    fled = do_flee()
                    if fled:
                        ui.stdscr.timeout(-1)
                        return "flee"

        elif menu_state == "spell":
            spells = player.get_spells()
            if action == "up":
                spell_cursor = max(0, spell_cursor - 1)
            elif action == "down":
                spell_cursor = min(len(spells) - 1, spell_cursor + 1)
            elif action == "confirm":
                if spells:
                    name, info = spells[spell_cursor]
                    if player.can_cast(name):
                        player.defending = False
                        do_player_spell(name)
                        menu_state = "command"
                        if monster.hp <= 0:
                            break
            elif action == "back":
                menu_state = "command"

    # --- 勝利処理 ---
    pause_timer()
    ui.stdscr.timeout(-1)

    victory_msgs = [
        ("normal", f"{monster.name} を たおした！"),
        ("normal", f"{monster.exp} の けいけんちを かくとく！"),
        ("normal", f"{monster.gold} ゴールド を てにいれた！"),
    ]
    add_msgs(victory_msgs)
    ui.draw_battle_screen(monster, player, msg_log, 0.0)
    ui.show_messages_typewriter(victory_msgs)

    player.exp += monster.exp
    player.gold += monster.gold

    # レベルアップ判定
    level_ups = player.check_level_up()
    for info in level_ups:
        ui.draw_battle_screen(monster, player, msg_log, 0.0)
        ui.show_level_up(info)

    return "win"


def game_loop(stdscr):
    """メインゲームループ"""
    ui = GameUI(stdscr)

    while True:
        ui.show_title_screen()
        player = Player()

        game_over = False
        for i, monster_class in enumerate(ENCOUNTER_ORDER):
            result = run_battle(ui, player, monster_class)

            if result == "lose":
                ui.show_game_over()
                game_over = True
                break
            elif result == "win":
                if i == len(ENCOUNTER_ORDER) - 1:
                    ui.show_ending(player)
                    game_over = True
                    break
                player.rest()
            elif result == "flee":
                player.rest()

        if game_over:
            continue


def main():
    try:
        curses.wrapper(game_loop)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
