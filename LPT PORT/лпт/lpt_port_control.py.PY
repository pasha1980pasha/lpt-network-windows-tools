import ctypes
import os
import sys
import time
import logging
import platform
import tkinter as tk
from tkinter import ttk, messagebox

# Настройка кодировки вывода для Windows
if platform.system() == "Windows":
    try:
        # Способ 1: Для новых версий Python
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8')
        # Способ 2: Для старых версий
        else:
            import io
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='ignore')
    except Exception:
        pass  # Если не получается, продолжаем без изменения кодировки

# Конфигурация
LPT_PORT = 0x378  # Стандартный адрес LPT1
DLL_PATH = r"C:\Users\паша\Desktop\inpout32.dll"  # Полный путь к DLL

# Маска для светодиодов (каждый бит соответствует светодиоду)
LED_MASKS = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40]

# Текущее состояние светодиодов (изначально все выключены)
led_states = [False] * len(LED_MASKS)  # Список булевых значений для каждого светодиода

# Цвета для кнопок
COLOR_ON = "green"
COLOR_OFF = "red"

def setup_logging():
    """Настройка логирования"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('lpt_control.log', encoding='utf-8'),
            logging.StreamHandler()
        ]
    )

def is_admin():
    """Проверка прав администратора для Windows"""
    try:
        if platform.system() != "Windows":
            return True  # Для не-Windows систем права не требуются
        
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def check_dll():
    """Проверка доступности DLL"""
    if not os.path.exists(DLL_PATH):
        logging.error(f"DLL не найдена по пути: {DLL_PATH}")
        messagebox.showerror("Ошибка", f"DLL не найдена по пути:\n{DLL_PATH}")
        return False

    try:
        # Проверка разрядности DLL
        python_arch = platform.architecture()[0]
        dll_arch = None
        
        # Определяем разрядность DLL по имени
        if '64' in DLL_PATH.lower():
            dll_arch = '64bit'
        elif '32' in DLL_path.lower() or 'x86' in DLL_path.lower():
            dll_arch = '32bit'
        
        if dll_arch and python_arch != dll_arch:
            error_msg = f"Ошибка: {dll_arch} DLL несовместима с {python_arch} Python"
            logging.error(error_msg)
            messagebox.showerror("Ошибка", error_msg)
            return False

        # Пробуем загрузить DLL
        test_load = ctypes.WinDLL(DLL_PATH)
        # Проверяем наличие необходимых функций
        if not hasattr(test_load, 'Out32'):
            logging.error(f"DLL не содержит функцию Out32")
            return False
            
        return True
    except Exception as e:
        logging.error(f"Ошибка загрузки DLL: {str(e)}")
        messagebox.showerror("Ошибка", f"Не удалось загрузить DLL:\n{str(e)}")
        return False

def set_lpt_data(lpt, value):
    """Устанавливает значение на порт LPT"""
    try:
        lpt.Out32(LPT_PORT, value)
        logging.info(f"Порт LPT: отправлено 0x{value:02X} ({bin(value)})")
    except Exception as e:
        logging.error(f"Ошибка при записи в порт LPT: {str(e)}")
        messagebox.showerror("Ошибка", f"Ошибка записи в порт:\n{str(e)}")

def toggle_led(led_number, buttons, lpt):
    """Переключает состояние светодиода и обновляет интерфейс"""
    try:
        led_states[led_number] = not led_states[led_number]

        # Обновляем значение порта LPT
        current_port_value = 0
        for i, state in enumerate(led_states):
            if state:
                current_port_value |= LED_MASKS[i]

        set_lpt_data(lpt, current_port_value)

        # Обновляем цвет кнопки
        if led_states[led_number]:
            buttons[led_number].config(bg=COLOR_ON, activebackground=COLOR_ON)
        else:
            buttons[led_number].config(bg=COLOR_OFF, activebackground=COLOR_OFF)
            
    except Exception as e:
        logging.error(f"Ошибка при переключении светодиода {led_number}: {str(e)}")

def create_gui(lpt):
    """Создает графический интерфейс"""
    root = tk.Tk()
    root.title("Управление LPT-портом")
    root.geometry("300x500")
    
    # Запрет изменения размера
    root.resizable(False, False)
    
    # Стиль
    style = ttk.Style()
    style.theme_use('clam')
    
    # Заголовок
    title_frame = ttk.Frame(root)
    title_frame.pack(fill=tk.X, padx=10, pady=10)
    
    ttk.Label(title_frame, text="Управление светодиодами", 
              font=('Arial', 14, 'bold')).pack()
    ttk.Label(title_frame, text=f"Порт: 0x{LPT_PORT:X}", 
              font=('Arial', 10)).pack()
    
    # Кнопки светодиодов
    buttons_frame = ttk.Frame(root)
    buttons_frame.pack(padx=10, pady=10)
    
    buttons = []
    for i in range(len(LED_MASKS)):
        frame = ttk.Frame(buttons_frame)
        frame.pack(pady=5)
        
        # Индикатор состояния
        indicator = tk.Label(frame, text="●", font=('Arial', 16), 
                           fg=COLOR_OFF, width=2)
        indicator.pack(side=tk.LEFT, padx=5)
        
        # Кнопка
        button = tk.Button(frame, text=f"LED {i+1}", width=15, height=1,
                         bg=COLOR_OFF, relief=tk.RAISED,
                         command=lambda led_number=i: toggle_led(led_number, buttons, lpt))
        button.pack(side=tk.LEFT)
        
        # Связываем индикатор с кнопкой
        button.indicator = indicator
        buttons.append(button)
    
    # Панель управления
    control_frame = ttk.Frame(root)
    control_frame.pack(fill=tk.X, padx=10, pady=20)
    
    # Кнопка ВКЛЮЧИТЬ ВСЕ
    all_on_btn = ttk.Button(control_frame, text="Включить все",
                          command=lambda: set_all_leds(True, buttons, lpt))
    all_on_btn.pack(side=tk.LEFT, padx=5)
    
    # Кнопка ВЫКЛЮЧИТЬ ВСЕ
    all_off_btn = ttk.Button(control_frame, text="Выключить все",
                           command=lambda: set_all_leds(False, buttons, lpt))
    all_off_btn.pack(side=tk.LEFT, padx=5)
    
    # Информация
    info_frame = ttk.LabelFrame(root, text="Информация")
    info_frame.pack(fill=tk.X, padx=10, pady=10)
    
    info_text = f"Устройство: {os.path.basename(DLL_PATH)}\n"
    info_text += f"Светодиодов: {len(LED_MASKS)}\n"
    info_text += f"Текущее состояние: 0x00"
    
    ttk.Label(info_frame, text=info_text, justify=tk.LEFT).pack(padx=5, pady=5)
    
    # Статус бар
    status_bar = ttk.Label(root, text="Готово", relief=tk.SUNKEN, anchor=tk.W)
    status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    root.status_bar = status_bar
    root.buttons = buttons
    
    return root, buttons

def set_all_leds(state, buttons, lpt):
    """Включает или выключает все светодиоды"""
    for i in range(len(led_states)):
        led_states[i] = state
    
    # Устанавливаем порт
    if state:
        set_lpt_data(lpt, 0xFF & ((1 << len(LED_MASKS)) - 1))
    else:
        set_lpt_data(lpt, 0x00)
    
    # Обновляем кнопки
    for i, button in enumerate(buttons):
        if state:
            button.config(bg=COLOR_ON, activebackground=COLOR_ON)
            if hasattr(button, 'indicator'):
                button.indicator.config(fg=COLOR_ON)
        else:
            button.config(bg=COLOR_OFF, activebackground=COLOR_OFF)
            if hasattr(button, 'indicator'):
                button.indicator.config(fg=COLOR_OFF)

def update_status(root, message):
    """Обновляет статус бар"""
    if hasattr(root, 'status_bar'):
        root.status_bar.config(text=message)

def main():
    """Основная функция"""
    setup_logging()
    logging.info("=== Управление LPT-портом (GUI) ===")
    
    # Проверка ОС
    if platform.system() != "Windows":
        logging.error("Скрипт работает только в Windows!")
        messagebox.showerror("Ошибка", "Этот скрипт работает только в Windows!")
        return
    
    # Проверка прав администратора
    if not is_admin():
        logging.error("Требуются права администратора!")
        # Попытка перезапуска с правами администратора
        try:
            ctypes.windll.shell32.ShellExecuteW(
                None, "runas", sys.executable, " ".join(sys.argv), None, 1
            )
        except:
            messagebox.showerror("Ошибка", 
                "Требуются права администратора!\n"
                "Запустите программу от имени администратора.")
        return
    
    # Проверка DLL
    if not check_dll():
        return
    
    try:
        # Загрузка драйвера
        lpt = ctypes.WinDLL(DLL_PATH)
        logging.info(f"Драйвер загружен: {os.path.basename(DLL_PATH)}")
        logging.info(f"Адрес порта: 0x{LPT_PORT:X}")
        
        # Инициализация порта (все выключено)
        set_lpt_data(lpt, 0x00)
        
        # Создание GUI
        root, buttons = create_gui(lpt)
        
        # Обработчик закрытия окна
        def on_closing():
            logging.info("Завершение работы. Выключение всех светодиодов.")
            set_lpt_data(lpt, 0x00)  # Выключаем все
            time.sleep(0.1)  # Даем время на выполнение команды
            root.destroy()
        
        root.protocol("WM_DELETE_WINDOW", on_closing)
        
        # Центрирование окна
        root.update_idletasks()
        width = root.winfo_width()
        height = root.winfo_height()
        x = (root.winfo_screenwidth() // 2) - (width // 2)
        y = (root.winfo_screenheight() // 2) - (height // 2)
        root.geometry(f'{width}x{height}+{x}+{y}')
        
        # Запуск GUI
        root.mainloop()
        
    except Exception as e:
        logging.critical(f"Фатальная ошибка: {str(e)}")
        messagebox.showerror("Фатальная ошибка", f"Произошла ошибка:\n{str(e)}")
    
    finally:
        # Гарантированное выключение светодиодов
        try:
            if 'lpt' in locals():
                set_lpt_data(lpt, 0x00)
                time.sleep(0.1)
        except Exception as e:
            logging.error(f"Ошибка при выключении светодиодов: {str(e)}")
        
        logging.info("Завершение программы.")

if __name__ == "__main__":
    main()
