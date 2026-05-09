#!/usr/bin/env python3
"""
pass_switch.py — интерактивный менеджер хранилищ pass для Termux
Использование: python pass_switch.py
"""

import os
import sys
import subprocess
import json
from pathlib import Path

# ── Конфиг ────────────────────────────────────────────────────────────────────

CONFIG_FILE = Path.home() / ".pass_switch.json"

DEFAULT_STORES = {
    "personal": str(Path.home() / ".password-store"),
    "work":     str(Path.home() / ".password-store-work"),
}

# ── Цвета (ANSI) ──────────────────────────────────────────────────────────────

RESET  = "\033[0m"
BOLD   = "\033[1m"
GREEN  = "\033[32m"
YELLOW = "\033[33m"
CYAN   = "\033[36m"
RED    = "\033[31m"
DIM    = "\033[2m"

def c(color, text):
    return f"{color}{text}{RESET}"

# ── Конфиг: загрузка / сохранение ────────────────────────────────────────────

def load_config():
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE) as f:
            return json.load(f)
    return {"stores": DEFAULT_STORES, "current": "personal"}

def save_config(cfg):
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)

# ── pass: обёртки ─────────────────────────────────────────────────────────────

def run_pass(store_path, *args):
    env = os.environ.copy()
    env["PASSWORD_STORE_DIR"] = store_path
    result = subprocess.run(["pass", *args], env=env)
    return result.returncode

def list_passwords(store_path):
    run_pass(store_path, "ls")

def sync_store(store_path):
    print(c(CYAN, "→ git pull..."))
    run_pass(store_path, "git", "pull")
    print(c(CYAN, "→ git push..."))
    run_pass(store_path, "git", "push")

def show_password(store_path, name):
    run_pass(store_path, "show", "-c", name)  # -c копирует в буфер

def add_password(store_path, name):
    run_pass(store_path, "generate", "--in-place", name, "20")

def clone_store(store_path, git_url):
    print(c(CYAN, f"→ Клонирую {git_url} → {store_path}"))
    result = subprocess.run(
        ["git", "clone", git_url, store_path]
    )
    return result.returncode == 0

# ── UI: вспомогательные ───────────────────────────────────────────────────────

def header(cfg):
    current = cfg["current"]
    store_path = cfg["stores"][current]
    exists = Path(store_path).exists()
    status = c(GREEN, "✓") if exists else c(RED, "✗ не найдено")
    print()
    print(c(BOLD, "╔══ pass switcher ══════════════════════╗"))
    print(c(BOLD, f"║  Хранилище: {c(YELLOW, current):<20}{status}  ") + c(BOLD, "║"))
    print(c(BOLD, f"║  Путь: {DIM}{store_path[:35]:<35}{RESET}{BOLD}  ║"))
    print(c(BOLD, "╚═══════════════════════════════════════╝"))
    print()

def menu_main(cfg):
    stores = cfg["stores"]
    current = cfg["current"]
    print(c(CYAN, "  Хранилища:"))
    for i, name in enumerate(stores, 1):
        marker = c(GREEN, "●") if name == current else c(DIM, "○")
        print(f"  {marker} [{i}] {name}")
    print()
    print("  [l] список паролей      [s] показать/скопировать пароль")
    print("  [y] синхронизировать    [a] добавить пароль")
    print("  [+] добавить хранилище  [-] удалить хранилище")
    print("  [c] клонировать репо    [q] выйти")
    print()

def prompt(msg):
    try:
        return input(c(BOLD, f"  {msg}: ")).strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return ""

# ── Действия ──────────────────────────────────────────────────────────────────

def switch_store(cfg):
    stores = list(cfg["stores"].keys())
    choice = prompt(f"Номер хранилища (1-{len(stores)})")
    try:
        idx = int(choice) - 1
        if 0 <= idx < len(stores):
            cfg["current"] = stores[idx]
            save_config(cfg)
            print(c(GREEN, f"  ✓ Переключено на «{stores[idx]}»"))
        else:
            print(c(RED, "  Неверный номер"))
    except ValueError:
        print(c(RED, "  Введите число"))

def add_store(cfg):
    name = prompt("Имя нового хранилища (например, work2)")
    if not name:
        return
    path = prompt(f"Путь (Enter = ~/.password-store-{name})")
    if not path:
        path = str(Path.home() / f".password-store-{name}")
    cfg["stores"][name] = path
    save_config(cfg)
    print(c(GREEN, f"  ✓ Добавлено: {name} → {path}"))

def remove_store(cfg):
    stores = list(cfg["stores"].keys())
    if len(stores) <= 1:
        print(c(RED, "  Нельзя удалить единственное хранилище"))
        return
    name = prompt("Имя хранилища для удаления")
    if name not in cfg["stores"]:
        print(c(RED, f"  Не найдено: {name}"))
        return
    if name == cfg["current"]:
        print(c(RED, "  Нельзя удалить активное хранилище"))
        return
    del cfg["stores"][name]
    save_config(cfg)
    print(c(GREEN, f"  ✓ Удалено из конфига (файлы не тронуты)"))

def do_clone(cfg):
    current = cfg["current"]
    store_path = cfg["stores"][current]
    if Path(store_path).exists():
        print(c(YELLOW, f"  Папка уже существует: {store_path}"))
        return
    url = prompt("Git URL репозитория")
    if url:
        clone_store(store_path, url)

def do_show(cfg):
    store_path = cfg["stores"][cfg["current"]]
    name = prompt("Имя пароля (например, email/gmail)")
    if name:
        show_password(store_path, name)

def do_add(cfg):
    store_path = cfg["stores"][cfg["current"]]
    name = prompt("Имя нового пароля")
    if name:
        add_password(store_path, name)

# ── Главный цикл ──────────────────────────────────────────────────────────────

def main():
    cfg = load_config()

    while True:
        os.system("clear")
        header(cfg)
        menu_main(cfg)

        stores = list(cfg["stores"].keys())
        choice = prompt("Действие").lower()

        if choice == "q":
            print(c(DIM, "  Пока!"))
            break
        elif choice in [str(i) for i in range(1, len(stores) + 1)]:
            cfg["current"] = stores[int(choice) - 1]
            save_config(cfg)
            print(c(GREEN, f"  ✓ Активно: {cfg['current']}"))
            input(c(DIM, "  Enter..."))
        elif choice == "l":
            store_path = cfg["stores"][cfg["current"]]
            list_passwords(store_path)
            input(c(DIM, "\n  Enter..."))
        elif choice == "s":
            do_show(cfg)
            input(c(DIM, "\n  Enter..."))
        elif choice == "y":
            store_path = cfg["stores"][cfg["current"]]
            sync_store(store_path)
            input(c(DIM, "\n  Enter..."))
        elif choice == "a":
            do_add(cfg)
            input(c(DIM, "\n  Enter..."))
        elif choice == "+":
            add_store(cfg)
            input(c(DIM, "\n  Enter..."))
        elif choice == "-":
            remove_store(cfg)
            input(c(DIM, "\n  Enter..."))
        elif choice == "c":
            do_clone(cfg)
            input(c(DIM, "\n  Enter..."))
        else:
            print(c(RED, "  Неизвестная команда"))
            input(c(DIM, "  Enter..."))

if __name__ == "__main__":
    main()
