import tkinter as tk
from tkinter import filedialog, messagebox
import os
import subprocess
from PIL import Image, ImageTk, ImageDraw, ImageFont
import threading

SAVE_FILE = "games.txt"
ICONS_DIR = "game_icons"

# Создаем папку для иконок если её нет
if not os.path.exists(ICONS_DIR):
    os.makedirs(ICONS_DIR)

# === Работа с файлами ===
def load_games():
    games = {}
    if os.path.exists(SAVE_FILE):
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            for line in f:
                parts = line.strip().split("|")
                if len(parts) >= 2:
                    name = parts[0]
                    path = parts[1]
                    icon = parts[2] if len(parts) > 2 else None
                    games[name] = {"path": path, "icon": icon}
    return games

def save_games(games_dict):
    with open(SAVE_FILE, "w", encoding="utf-8") as f:
        for name, data in games_dict.items():
            icon_path = data.get("icon", "")
            f.write(f"{name}|{data['path']}|{icon_path}\n")

# === Вспомогательные функции ===
def resize_image(image_path, size=(150, 200)):
    try:
        img = Image.open(image_path)
        # Создаем маску для скругленных углов
        mask = Image.new("L", size, 0)
        draw_mask = ImageDraw.Draw(mask)
        draw_mask.rounded_rectangle([(0, 0), size], radius=15, fill=255)
        
        img = img.resize(size, Image.Resampling.LANCZOS)
        
        # Применяем скругленные углы
        result = Image.new("RGBA", size, (0, 0, 0, 0))
        result.paste(img, (0, 0), mask)
        return ImageTk.PhotoImage(result)
    except:
        return None

def create_default_icon(game_name, size=(150, 200)):
    # Создаем красивую иконку с градиентом
    img = Image.new('RGB', size, color='#0f0f0f')
    draw = ImageDraw.Draw(img)
    
    # Градиентный фон
    for i in range(size[1]):
        r = int(15 + (i / size[1]) * 30)
        g = int(15 + (i / size[1]) * 40)
        b = int(25 + (i / size[1]) * 50)
        draw.line([(0, i), (size[0], i)], fill=(r, g, b))
    
    # Скругленные углы
    draw.rounded_rectangle([(0, 0), size], radius=15, fill=None, outline="#00ffff", width=3)
    
    try:
        font_large = ImageFont.truetype("arial.ttf", 32)
        font_small = ImageFont.truetype("arial.ttf", 14)
    except:
        font_large = ImageFont.load_default()
        font_small = ImageFont.load_default()
    
    # Первые две буквы названия
    text = game_name[:2].upper() if len(game_name) >= 2 else game_name[0].upper() + "?"
    
    bbox = draw.textbbox((0, 0), text, font=font_large)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    
    position = ((size[0] - text_width) // 2, (size[1] - text_height) // 2 - 10)
    draw.text(position, text, fill="#00ffff", font=font_large)
    
    # Подпись
    name_text = game_name[:12] + "..." if len(game_name) > 12 else game_name
    bbox_small = draw.textbbox((0, 0), name_text, font=font_small)
    text_width_small = bbox_small[2] - bbox_small[0]
    position_small = ((size[0] - text_width_small) // 2, size[1] - 30)
    draw.text(position_small, name_text, fill="white", font=font_small)
    
    # Сохраняем временно
    temp_path = os.path.join(ICONS_DIR, f"temp_{game_name}.png")
    img.save(temp_path)
    return temp_path

def search_icon_online(game_name):
    """Пытается найти иконку игры онлайн (упрощенная версия)"""
    return create_default_icon(game_name)

# === Логика ===
def launch_game(path):
    if os.path.exists(path):
        try:
            subprocess.Popen(path)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось запустить игру:\n{e}")
    else:
        messagebox.showerror("Ошибка", f"Файл не найден:\n{path}")

def add_game():
    global games
    filepath = filedialog.askopenfilename(
        title="Выберите exe файл игры", 
        filetypes=[("EXE файлы", "*.exe"), ("Все файлы", "*.*")]
    )
    if filepath:
        name = os.path.splitext(os.path.basename(filepath))[0]
        
        # Запрашиваем иконку
        icon_path = filedialog.askopenfilename(
            title="Выберите иконку для игры (опционально)",
            filetypes=[("Изображения", "*.png *.jpg *.jpeg *.bmp *.ico")]
        )
        
        if not icon_path:
            # Пытаемся найти иконку автоматически
            messagebox.showinfo("Поиск иконки", "Пытаемся найти подходящую иконку...")
            icon_path = search_icon_online(name)
        
        games[name] = {"path": filepath, "icon": icon_path}
        save_games(games)
        refresh_game_buttons()

def add_custom_icon(game_name):
    global games
    icon_path = filedialog.askopenfilename(
        title="Выберите иконку для игры",
        filetypes=[("Изображения", "*.png *.jpg *.jpeg *.bmp *.ico")]
    )
    if icon_path:
        games[game_name]["icon"] = icon_path
        save_games(games)
        refresh_game_buttons()

def delete_game(game_name):
    global games
    result = messagebox.askyesno("Удаление", f"Вы уверены, что хотите удалить игру '{game_name}'?")
    if result:
        # Удаляем иконку если она существует
        if games[game_name].get("icon") and os.path.exists(games[game_name]["icon"]):
            try:
                if "temp_" in games[game_name]["icon"]:
                    os.remove(games[game_name]["icon"])
            except:
                pass
        del games[game_name]
        save_games(games)
        refresh_game_buttons()

# === Улучшенный UI Pulse Launcher ===
def create_game_card(parent, game_name, game_data):
    # Основной фрейм для карточки игры
    card_frame = tk.Frame(parent, bg="#0a0a0a", relief="flat", bd=0)
    card_frame.pack(pady=15, padx=10, fill="x")
    
    # Внутренний фрейм с градиентной обводкой
    inner_frame = tk.Frame(card_frame, bg="#1a1a1a", relief="flat", bd=1)
    inner_frame.pack(fill="x", padx=5, pady=5)
    
    # Верхняя часть с иконкой и информацией
    top_frame = tk.Frame(inner_frame, bg="#1a1a1a")
    top_frame.pack(fill="x", padx=15, pady=15)
    
    # Загружаем иконку
    icon_path = game_data.get("icon")
    icon_image = None
    
    if icon_path and os.path.exists(icon_path):
        icon_image = resize_image(icon_path, (150, 200))
    
    if not icon_image:
        # Создаем стандартную иконку
        default_icon_path = create_default_icon(game_name, (150, 200))
        icon_image = resize_image(default_icon_path, (150, 200))
    
    # Иконка игры
    if icon_image:
        icon_label = tk.Label(top_frame, image=icon_image, bg="#1a1a1a", cursor="hand2")
        icon_label.image = icon_image  # Сохраняем ссылку
        icon_label.pack(side="left", padx=15, pady=10)
        # Добавляем обработчик клика для запуска
        icon_label.bind("<Button-1>", lambda e, p=game_data["path"]: launch_game(p))
    
    # Информация об игре
    info_frame = tk.Frame(top_frame, bg="#1a1a1a")
    info_frame.pack(side="left", fill="both", expand=True, padx=20)
    
    # Название игры с стильным шрифтом
    name_label = tk.Label(info_frame, text=game_name, font=("Arial", 20, "bold"),
                         fg="#00ffff", bg="#1a1a1a", anchor="w")
    name_label.pack(fill="x", pady=(15, 5))
    
    # Путь к игре
    path_label = tk.Label(info_frame, text=game_data["path"], font=("Arial", 10),
                         fg="#888888", bg="#1a1a1a", anchor="w")
    path_label.pack(fill="x", pady=(0, 15))
    
    # Статус доступности
    status_color = "#00ff00" if os.path.exists(game_data["path"]) else "#ff4444"
    status_text = "✓ Доступна" if os.path.exists(game_data["path"]) else "✗ Файл не найден"
    status_label = tk.Label(info_frame, text=status_text, font=("Arial", 11, "bold"),
                           fg=status_color, bg="#1a1a1a", anchor="w")
    status_label.pack(fill="x", pady=(0, 10))
    
    # Нижняя часть с кнопками
    button_frame = tk.Frame(inner_frame, bg="#252525")
    button_frame.pack(fill="x", padx=0, pady=0)
    
    # Кнопки действий
    btn_play = tk.Button(button_frame, text="🚀 ЗАПУСК", font=("Arial", 12, "bold"),
                        command=lambda p=game_data["path"]: launch_game(p),
                        bg="#0077ff", fg="white", relief="flat", 
                        width=12, height=1, cursor="hand2")
    btn_play.pack(side="left", padx=10, pady=12)
    
    btn_icon = tk.Button(button_frame, text="🎨 ИКОНКА", font=("Arial", 10),
                        command=lambda gn=game_name: add_custom_icon(gn),
                        bg="#444444", fg="white", relief="flat", 
                        width=10, height=1, cursor="hand2")
    btn_icon.pack(side="left", padx=5, pady=12)
    
    btn_delete = tk.Button(button_frame, text="🗑 УДАЛИТЬ", font=("Arial", 10),
                          command=lambda gn=game_name: delete_game(gn),
                          bg="#ff4444", fg="white", relief="flat", 
                          width=10, height=1, cursor="hand2")
    btn_delete.pack(side="right", padx=10, pady=12)
    
    # Добавляем анимацию при наведении
    def on_enter(e):
        inner_frame.configure(bg="#2a2a2a")
        top_frame.configure(bg="#2a2a2a")
        info_frame.configure(bg="#2a2a2a")
    
    def on_leave(e):
        inner_frame.configure(bg="#1a1a1a")
        top_frame.configure(bg="#1a1a1a")
        info_frame.configure(bg="#1a1a1a")
    
    inner_frame.bind("<Enter>", on_enter)
    inner_frame.bind("<Leave>", on_leave)
    top_frame.bind("<Enter>", on_enter)
    top_frame.bind("<Leave>", on_leave)
    info_frame.bind("<Enter>", on_enter)
    info_frame.bind("<Leave>", on_leave)
    
    return card_frame

def refresh_game_buttons():
    global games
    for widget in frame_inner.winfo_children():
        widget.destroy()
    
    if not games:
        # Стильное сообщение если нет игр
        empty_frame = tk.Frame(frame_inner, bg="#0a0a0a")
        empty_frame.pack(expand=True, fill="both", pady=100)
        
        empty_label = tk.Label(empty_frame, text="🎮", font=("Arial", 64),
                              fg="#00ffff", bg="#0a0a0a")
        empty_label.pack(pady=20)
        
        empty_text = tk.Label(empty_frame, text="КОЛЛЕКЦИЯ ПУСТА", 
                             font=("Arial", 24, "bold"), fg="white", bg="#0a0a0a")
        empty_text.pack(pady=10)
        
        empty_subtext = tk.Label(empty_frame, 
                               text="Добавьте свои первые игры, чтобы начать\nиспользовать Pulse Launcher",
                               font=("Arial", 12), fg="#888888", bg="#0a0a0a")
        empty_subtext.pack(pady=10)
    else:
        for game_name, game_data in games.items():
            create_game_card(frame_inner, game_name, game_data)
    update_status()

def update_status():
    global games
    status_label.config(text=f"🎯 Игр в коллекции: {len(games)} | 💫 Pulse Launcher")

# === Инициализация приложения ===
games = load_games()

# Создаем главное окно
root = tk.Tk()
root.title("💫 Pulse Launcher - Ваша игровая коллекция")
root.geometry("1000x800")
root.configure(bg="#0a0a0a")
root.minsize(900, 700)

# Стильный верхний бар с градиентом
header_frame = tk.Frame(root, bg="#0a0a0a", height=120)
header_frame.pack(fill="x")
header_frame.pack_propagate(False)

# Фон заголовка с градиентом
header_bg = tk.Frame(header_frame, bg="#001122")
header_bg.place(relwidth=1, relheight=1)

# Заголовок
title_frame = tk.Frame(header_frame, bg="#001122")
title_frame.pack(expand=True, fill="both")

title = tk.Label(title_frame, text="💫 PULSE LAUNCHER", 
                font=("Arial", 28, "bold"), fg="#00ffff", bg="#001122")
title.pack(pady=(20, 5))

subtitle = tk.Label(title_frame, text="Ваша игровая коллекция нового поколения", 
                   font=("Arial", 12), fg="#88ffff", bg="#001122")
subtitle.pack(pady=(0, 20))

# Основная область с прокруткой
main_frame = tk.Frame(root, bg="#0a0a0a")
main_frame.pack(fill="both", expand=True, padx=30, pady=20)

# Создаем canvas и scrollbar для скроллинга
canvas = tk.Canvas(main_frame, bg="#0a0a0a", highlightthickness=0)
scrollbar = tk.Scrollbar(main_frame, orient="vertical", command=canvas.yview, 
                        bg="#333333", troughcolor="#0a0a0a", width=12)
frame_inner = tk.Frame(canvas, bg="#0a0a0a")

frame_inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

canvas.create_window((0, 0), window=frame_inner, anchor="nw", width=canvas.winfo_width())
canvas.configure(yscrollcommand=scrollbar.set)

# Упаковка элементов прокрутки
canvas.pack(side="left", fill="both", expand=True)
scrollbar.pack(side="right", fill="y")

# Обновление ширины внутреннего фрейма при изменении размера canvas
def on_canvas_configure(event):
    canvas.itemconfig("all", width=event.width)

canvas.bind("<Configure>", on_canvas_configure)

# Панель управления
control_frame = tk.Frame(root, bg="#0a0a0a")
control_frame.pack(fill="x", pady=20, padx=30)

# Кнопка добавления игры в стиле Pulse
btn_add = tk.Button(control_frame, text="✨ ДОБАВИТЬ ИГРУ", 
                   font=("Arial", 14, "bold"), command=add_game,
                   bg="#00aaaa", fg="white", activebackground="#008888",
                   activeforeground="white", relief="flat", 
                   width=20, height=2, cursor="hand2",
                   bd=0, highlightthickness=0)
btn_add.pack(pady=10)

# Эффект при наведении на кнопку
def on_btn_enter(e):
    e.widget.configure(bg="#00cccc")
def on_btn_leave(e):
    e.widget.configure(bg="#00aaaa")
btn_add.bind("<Enter>", on_btn_enter)
btn_add.bind("<Leave>", on_btn_leave)

# Статус бар
status_frame = tk.Frame(root, bg="#001122")
status_frame.pack(fill="x", side="bottom")

status_label = tk.Label(status_frame, text=f"🎯 Игр в коллекции: {len(games)} | 💫 Pulse Launcher", 
                       font=("Arial", 10, "bold"), fg="#88ffff", bg="#001122")
status_label.pack(pady=8)

# Инициализация интерфейса
refresh_game_buttons()

# Запускаем обновление статуса
root.after(1000, update_status)

root.mainloop()
