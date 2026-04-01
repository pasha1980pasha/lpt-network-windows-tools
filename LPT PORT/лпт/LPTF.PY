# LPT_GUI_FULL.PY - Полное управление LPT-портом с индикацией входов и морганием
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

# Все выходные пины LPT (D0-D7, C0-C3)
OUTPUT_PINS = {
    'D0': (2, 0x01), 'D1': (3, 0x02), 'D2': (4, 0x04), 'D3': (5, 0x08),
    'D4': (6, 0x10), 'D5': (7, 0x20), 'D6': (8, 0x40), 'D7': (9, 0x80),
    'C0': (1, 0x01), 'C1': (14, 0x02), 'C2': (16, 0x04), 'C3': (17, 0x08)
}

# Все входные пины LPT
INPUT_PINS = {
    'S3': (15, "Error"), 'S4': (13, "Select"), 'S5': (12, "PaperEnd"),
    'S6': (10, "Ack"), 'S7': (11, "Busy")
}

# Цвета для состояний
COLOR_ON = "green"
COLOR_OFF = "red"
COLOR_INPUT_HIGH = "blue"
COLOR_INPUT_LOW = "gray"
COLOR_LABEL = "lightgray"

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
        if platform.architecture()[0] == '32bit' and '64' in DLL_PATH.lower():
            logging.error("Ошибка: 64-битная DLL несовместима с 32-битным Python")
            return False

        test_load = ctypes.WinDLL(DLL_PATH)
        test_load.Out32(LPT_PORT, 0x00)
        return True
    except Exception as e:
        logging.error(f"Ошибка загрузки DLL: {str(e)}")
        return False

def set_lpt_data(lpt, data_value, control_value=0):
    """Устанавливает значения в порт LPT"""
    try:
        # Записываем данные в порт данных (0x378)
        lpt.Out32(LPT_PORT, data_value)
        
        # Записываем управляющие сигналы (0x37A)
        # Управляющие пины инверсные, поэтому инвертируем значение
        control_port = LPT_PORT + 2
        lpt.Out32(control_port, (~control_value) & 0x0F)
        
        logging.info(f"Data: 0x{data_value:02X}, Control: 0x{control_value:02X}")
    except Exception as e:
        logging.error(f"Ошибка при записи в порт LPT: {str(e)}")

def read_inputs(lpt):
    """Считывает состояние входных пинов"""
    try:
        status_port = LPT_PORT + 1  # Порт статуса (0x379)
        status = lpt.Inp32(status_port)
        
        # Разбираем биты статуса (инвертируем где нужно)
        inputs = {
            'S3': not (status & 0x08),  # Error (инвертированный)
            'S4': bool(status & 0x10),  # Select
            'S5': bool(status & 0x20),  # PaperEnd
            'S6': not (status & 0x40),  # Ack (инвертированный)
            'S7': not (status & 0x80)   # Busy (инвертированный)
        }
        return inputs
    except Exception as e:
        logging.error(f"Ошибка чтения порта статуса: {str(e)}")
        return {pin: False for pin in INPUT_PINS}

class LPTController:
    def __init__(self, root, lpt):
        self.root = root
        self.lpt = lpt
        self.output_states = {name: False for name in OUTPUT_PINS}
        self.blink_frequency = 1.0  # NEW: Частота моргания (Гц)
        self.blink_active = False   # NEW: Флаг активности моргания
        self.blink_pin = None      # NEW: Текущий пин для моргания
        self.create_ui()
        self.update_inputs()
    
    def create_ui(self):
        """Создает интерфейс управления"""
        self.root.title("Полное управление LPT-портом")
        
        # Основные фреймы
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Фрейм выходов
        output_frame = ttk.LabelFrame(main_frame, text="Выходные пины", padding="5")
        output_frame.pack(fill=tk.BOTH, expand=True, side=tk.LEFT, padx=5)
        
        # Фрейм входов
        input_frame = ttk.LabelFrame(main_frame, text="Входные пины", padding="5")
        input_frame.pack(fill=tk.BOTH, expand=True, side=tk.RIGHT, padx=5)
        
        # Создаем кнопки для выходов
        self.output_buttons = {}
        for i, (name, (pin, mask)) in enumerate(OUTPUT_PINS.items()):
            btn = tk.Button(
                output_frame, 
                text=f"{name} (Pin {pin})", 
                width=10,
                bg=COLOR_OFF,
                command=lambda n=name: self.toggle_output(n)
            )
            btn.grid(row=i//4, column=i%4, padx=5, pady=5)
            self.output_buttons[name] = btn
        
        # Создаем индикаторы для входов
        self.input_labels = {}
        for i, (name, (pin, desc)) in enumerate(INPUT_PINS.items()):
            frame = ttk.Frame(input_frame)
            frame.pack(fill=tk.X, pady=2)
            
            lbl_name = tk.Label(frame, text=f"{name} (Pin {pin}):", width=12, anchor='w', bg=COLOR_LABEL)
            lbl_name.pack(side=tk.LEFT)
            
            lbl_desc = tk.Label(frame, text=desc, width=10, anchor='w', bg=COLOR_LABEL)
            lbl_desc.pack(side=tk.LEFT, padx=5)
            
            lbl_state = tk.Label(frame, text="LOW", width=8, bg=COLOR_INPUT_LOW)
            lbl_state.pack(side=tk.RIGHT)
            
            self.input_labels[name] = lbl_state

        # NEW: Фрейм управления морганием
        blink_frame = ttk.LabelFrame(main_frame, text="Моргание светодиодом", padding="5")
        blink_frame.pack(fill=tk.X, pady=10)

        # Выбор пина для моргания
        ttk.Label(blink_frame, text="Пин:").pack(side=tk.LEFT)
        self.blink_pin_var = tk.StringVar()
        self.blink_pin_combobox = ttk.Combobox(blink_frame, textvariable=self.blink_pin_var, values=list(OUTPUT_PINS.keys()))
        self.blink_pin_combobox.pack(side=tk.LEFT, padx=5)
        self.blink_pin_combobox.set("D0")

        # Выбор частоты
        ttk.Label(blink_frame, text="Частота (Гц):").pack(side=tk.LEFT)
        self.freq_var = tk.DoubleVar(value=1.0)
        self.freq_scale = ttk.Scale(blink_frame, from_=0.1, to=10, variable=self.freq_var)
        self.freq_scale.pack(side=tk.LEFT, padx=5)
        self.freq_label = ttk.Label(blink_frame, text="1.0 Гц")
        self.freq_label.pack(side=tk.LEFT)

        # Кнопки управления
        self.start_btn = ttk.Button(blink_frame, text="Старт", command=self.start_blinking)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        self.stop_btn = ttk.Button(blink_frame, text="Стоп", command=self.stop_blinking, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT)
    
    def toggle_output(self, name):
        """Переключает состояние выхода"""
        if self.blink_active and name == self.blink_pin:
            self.stop_blinking()
        self.output_states[name] = not self.output_states[name]
        self.update_outputs()
    
    def update_outputs(self):
        """Обновляет состояния всех выходов"""
        data_value = 0
        control_value = 0
        for name, state in self.output_states.items():
            pin, mask = OUTPUT_PINS[name]
            if state:
                if name.startswith('D'):
                    data_value |= mask
                else:
                    control_value |= mask
        set_lpt_data(self.lpt, data_value, control_value)
        # Обновляем цвета кнопок
        for name, btn in self.output_buttons.items():
            btn.config(bg=COLOR_ON if self.output_states[name] else COLOR_OFF)
    
    def start_blinking(self):
        """Запускает моргание выбранного пина"""
        if not self.blink_active:
            self.blink_pin = self.blink_pin_var.get()
            self.blink_frequency = self.freq_var.get()
            self.blink_active = True
            self.start_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.NORMAL)
            self.blink_loop()
    
    def stop_blinking(self):
        """Останавливает моргание"""
        if self.blink_active:
            self.blink_active = False
            self.output_states[self.blink_pin] = False
            self.update_outputs()
            self.start_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)
    
    def blink_loop(self):
        """Цикл моргания"""
        if self.blink_active:
            self.output_states[self.blink_pin] = not self.output_states[self.blink_pin]
            self.update_outputs()
            delay = int(500 / self.blink_frequency)  # Период в мс
            self.root.after(delay, self.blink_loop)
    
    def update_inputs(self):
        """Обновляет состояние входов"""
        inputs = read_inputs(self.lpt)
        for name, state in inputs.items():
            lbl = self.input_labels[name]
            if state:
                lbl.config(text="HIGH", bg=COLOR_INPUT_HIGH)
            else:
                lbl.config(text="LOW", bg=COLOR_INPUT_LOW)
        self.root.after(200, self.update_inputs)

def main():
    setup_logging()
    logging.info("=== Полное управление LPT-портом ===")
    
    if not is_admin():
        logging.error("Требуются права администратора!")
        tk.messagebox.showerror("Ошибка", "Требуются права администратора!")
        return
    
    if not check_dll():
        logging.error("Не удалось загрузить DLL")
        tk.messagebox.showerror("Ошибка", "Не удалось загрузить DLL. Проверьте путь и разрядность.")
        return
    
    try:
        lpt = ctypes.WinDLL(DLL_PATH)
        logging.info(f"Драйвер загружен: {DLL_PATH}")
        
        root = tk.Tk()
        app = LPTController(root, lpt)
        
        def on_closing():
            logging.info("Завершение работы...")
            set_lpt_data(lpt, 0, 0)  # Выключить все выходы
            root.destroy()
        
        root.protocol("WM_DELETE_WINDOW", on_closing)
        root.mainloop()
    
    except Exception as e:
        logging.critical(f"Фатальная ошибка: {str(e)}")
        tk.messagebox.showerror("Ошибка", str(e))
    finally:
        try:
            if 'lpt' in locals():
                set_lpt_data(lpt, 0, 0)
        except:
            pass
        logging.info("Программа завершена.")

if __name__ == "__main__":
    if platform.system() != "Windows":
        print("Ошибка: Скрипт работает только в Windows!")
    else:
        main()