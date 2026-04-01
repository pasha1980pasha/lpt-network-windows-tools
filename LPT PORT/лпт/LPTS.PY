# LPT_GUI.PY - Управление LPT-портом с графическим интерфейсом
import ctypes
import os
import sys
import time
import logging
import platform
import tkinter as tk
from tkinter import ttk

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
            logging.FileHandler('lpt_control.log'),
            logging.StreamHandler()
        ]
    )

def is_admin():
    """Проверка прав администратора"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def check_dll():
    """Проверка доступности DLL"""
    if not os.path.exists(DLL_PATH):
        logging.error(f"DLL не найдена по пути: {DLL_PATH}")
        return False

    try:
        # Проверка разрядности DLL
        if platform.architecture()[0] == '32bit' and '64' in DLL_PATH.lower():
            logging.error("Ошибка: 64-битная DLL несовместима с 32-битным Python")
            return False

        test_load = ctypes.WinDLL(DLL_PATH)
        test_load.Out32(LPT_PORT, 0x00)  # Проверка записи в порт
        return True
    except Exception as e:
        logging.error(f"Ошибка загрузки DLL: {str(e)}")
        return False

def set_lpt_data(lpt, value):
    """Устанавливает значение на порт LPT"""
    try:
        lpt.Out32(LPT_PORT, value)
        logging.info(f"Порт LPT: отправлено 0x{value:02X} ({bin(value)})")
    except Exception as e:
        logging.error(f"Ошибка при записи в порт LPT: {str(e)}")

def toggle_led(led_number, buttons, lpt):
    """Переключает состояние светодиода и обновляет интерфейс"""
    led_states[led_number] = not led_states[led_number]

    # Обновляем значение порта LPT
    current_port_value = 0
    for i, state in enumerate(led_states):
        if state:
            current_port_value |= LED_MASKS[i]

    set_lpt_data(lpt, current_port_value)

    # Обновляем цвет кнопки
    if led_states[led_number]:
        buttons[led_number].config(bg=COLOR_ON)
    else:
        buttons[led_number].config(bg=COLOR_OFF)


def create_gui(lpt):
    """Создает графический интерфейс"""
    root = tk.Tk()
    root.title("Управление LPT-портом")

    buttons = []
    for i in range(len(LED_MASKS)):
        button = tk.Button(root, text=f"LED {i+1}", width=10, height=2,
                           bg=COLOR_OFF,  # Изначально все выключены
                           command=lambda led_number=i: toggle_led(led_number, buttons, lpt))  # Замыкание
        button.pack(pady=5)
        buttons.append(button)

    return root, buttons


def main():
    setup_logging()
    logging.info("=== Управление LPT-портом (GUI) ===")

    if not is_admin():
        logging.error("Требуются права администратора!")
        tk.messagebox.showerror("Ошибка", "Требуются права администратора!")
        return

    if not check_dll():
        logging.error("Не удалось инициализировать драйвер")
        tk.messagebox.showerror("Ошибка", "Не удалось инициализировать драйвер. Проверьте:\n1. Разрядность Python и DLL (должны совпадать)\n2. Файл не заблокирован Windows\n3. DLL находится по пути: {DLL_PATH}")
        return

    try:
        lpt = ctypes.WinDLL(DLL_PATH)
        logging.info(f"Драйвер загружен: {os.path.basename(DLL_PATH)}")
        logging.info(f"Адрес порта: 0x{LPT_PORT:X}")

        root, buttons = create_gui(lpt)

        # Обработчик закрытия окна (выключает все светодиоды)
        def on_closing():
            logging.info("Завершение работы. Выключение всех светодиодов.")
            set_lpt_data(lpt, 0)  # Выключаем все
            root.destroy()

        root.protocol("WM_DELETE_WINDOW", on_closing)  # Перехват закрытия окна

        root.mainloop()  # Запуск GUI

    except Exception as e:
        logging.critical(f"Фатальная ошибка: {str(e)}")
        tk.messagebox.showerror("Фатальная ошибка", str(e)) # Отображение ошибки в GUI
    finally:
        # Гарантированное выключение светодиодов при любом исходе
        try:
            if 'lpt' in locals():
                set_lpt_data(lpt, 0)
        except Exception as e:
            logging.error(f"Ошибка при выключении светодиодов: {str(e)}")
        logging.info("Завершение программы.")


if __name__ == "__main__":
    if platform.system() != "Windows":
        print("Ошибка: Скрипт работает только в Windows!")
    else:
        main()