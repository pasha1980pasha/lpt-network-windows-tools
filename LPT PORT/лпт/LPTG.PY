# LPT_STEPPER.PY - Управление шаговым двигателем через LPT-порт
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

# Пины LPT для управления шаговым двигателем (используем D0-D3)
STEPPER_PINS = {
    'D0': (2, 0x01),  # Фаза A
    'D1': (3, 0x02),  # Фаза A'
    'D2': (4, 0x04),  # Фаза B
    'D3': (5, 0x08)   # Фаза B'
}

# Последовательности для разных режимов работы
STEP_SEQUENCES = {
    "Полный шаг (1 фаза)": [
        [1, 0, 0, 0],
        [0, 1, 0, 0],
        [0, 0, 1, 0],
        [0, 0, 0, 1]
    ],
    "Полный шаг (2 фазы)": [
        [1, 1, 0, 0],
        [0, 1, 1, 0],
        [0, 0, 1, 1],
        [1, 0, 0, 1]
    ],
    "Полушаг": [
        [1, 0, 0, 0],
        [1, 1, 0, 0],
        [0, 1, 0, 0],
        [0, 1, 1, 0],
        [0, 0, 1, 0],
        [0, 0, 1, 1],
        [0, 0, 0, 1],
        [1, 0, 0, 1]
    ]
}

COLOR_ON = "green"
COLOR_OFF = "red"
COLOR_LABEL = "lightgray"

def setup_logging():
    """Настройка логирования"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('lpt_stepper.log'),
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

def set_lpt_data(lpt, data_value):
    """Устанавливает значения в порт LPT"""
    try:
        lpt.Out32(LPT_PORT, data_value)
        logging.debug(f"Data: 0x{data_value:02X}")
    except Exception as e:
        logging.error(f"Ошибка при записи в порт LPT: {str(e)}")

class StepperController:
    def __init__(self, root, lpt):
        self.root = root
        self.lpt = lpt
        self.current_step = 0
        self.direction = 1  # 1 - вперед, -1 - назад
        self.running = False
        self.step_delay = 100  # мс
        self.mode = "Полный шаг (2 фазы)"
        self.sequence = STEP_SEQUENCES[self.mode]
        self.create_ui()
    
    def create_ui(self):
        """Создает интерфейс управления"""
        self.root.title("Управление шаговым двигателем через LPT")
        
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Фрейм управления
        control_frame = ttk.LabelFrame(main_frame, text="Управление двигателем", padding="10")
        control_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Выбор режима
        ttk.Label(control_frame, text="Режим работы:").grid(row=0, column=0, sticky='w')
        self.mode_var = tk.StringVar(value=self.mode)
        self.mode_menu = ttk.Combobox(control_frame, textvariable=self.mode_var, 
                                     values=list(STEP_SEQUENCES.keys()))
        self.mode_menu.grid(row=0, column=1, padx=5, pady=5, sticky='ew')
        self.mode_menu.bind("<<ComboboxSelected>>", self.update_mode)
        
        # Управление направлением
        ttk.Label(control_frame, text="Направление:").grid(row=1, column=0, sticky='w')
        self.dir_var = tk.IntVar(value=1)
        ttk.Radiobutton(control_frame, text="Вперед", variable=self.dir_var, value=1).grid(row=1, column=1, sticky='w')
        ttk.Radiobutton(control_frame, text="Назад", variable=self.dir_var, value=-1).grid(row=1, column=2, sticky='w')
        
        # Управление скоростью
        ttk.Label(control_frame, text="Скорость (мс/шаг):").grid(row=2, column=0, sticky='w')
        self.speed_var = tk.IntVar(value=self.step_delay)
        self.speed_scale = ttk.Scale(control_frame, from_=10, to=500, variable=self.speed_var, 
                                    command=lambda v: self.speed_label.config(text=f"{float(v):.0f} мс"))
        self.speed_scale.grid(row=2, column=1, columnspan=2, padx=5, sticky='ew')
        self.speed_label = ttk.Label(control_frame, text=f"{self.step_delay} мс")
        self.speed_label.grid(row=2, column=3, padx=5)
        
        # Кнопки управления
        btn_frame = ttk.Frame(control_frame)
        btn_frame.grid(row=3, column=0, columnspan=4, pady=10)
        
        self.start_btn = ttk.Button(btn_frame, text="Старт", command=self.start_motor)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = ttk.Button(btn_frame, text="Стоп", command=self.stop_motor, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        self.step_btn = ttk.Button(btn_frame, text="Один шаг", command=self.do_single_step)
        self.step_btn.pack(side=tk.LEFT, padx=5)
        
        # Индикация состояния фаз
        phase_frame = ttk.LabelFrame(main_frame, text="Состояние фаз", padding="10")
        phase_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        self.phase_labels = {}
        for i, (name, (pin, mask)) in enumerate(STEPPER_PINS.items()):
            frame = ttk.Frame(phase_frame)
            frame.pack(fill=tk.X, pady=2)
            
            lbl_name = tk.Label(frame, text=f"{name} (Pin {pin}):", width=10, anchor='w', bg=COLOR_LABEL)
            lbl_name.pack(side=tk.LEFT)
            
            lbl_state = tk.Label(frame, text="OFF", width=8, bg=COLOR_OFF)
            lbl_state.pack(side=tk.RIGHT)
            
            self.phase_labels[name] = lbl_state
    
    def update_mode(self, event=None):
        """Обновляет режим работы"""
        self.mode = self.mode_var.get()
        self.sequence = STEP_SEQUENCES[self.mode]
        self.current_step = 0  # Сброс текущего шага при смене режима
        self.update_phases()
    
    def update_phases(self):
        """Обновляет состояние фаз на порту и в интерфейсе"""
        step_data = self.sequence[self.current_step % len(self.sequence)]
        data_value = 0
        
        for i, (name, (pin, mask)) in enumerate(STEPPER_PINS.items()):
            state = step_data[i]
            if state:
                data_value |= mask
            # Обновляем индикаторы
            lbl = self.phase_labels[name]
            lbl.config(text="ON" if state else "OFF", bg=COLOR_ON if state else COLOR_OFF)
        
        set_lpt_data(self.lpt, data_value)
    
    def do_single_step(self):
        """Выполняет один шаг"""
        self.direction = self.dir_var.get()
        self.current_step = (self.current_step + self.direction) % len(self.sequence)
        self.update_phases()
    
    def start_motor(self):
        """Запускает непрерывное вращение"""
        if not self.running:
            self.running = True
            self.direction = self.dir_var.get()
            self.step_delay = self.speed_var.get()
            self.start_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.NORMAL)
            self.mode_menu.config(state=tk.DISABLED)
            self.do_stepping()
    
    def stop_motor(self):
        """Останавливает вращение"""
        if self.running:
            self.running = False
            self.start_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)
            self.mode_menu.config(state=tk.NORMAL)
            # Выключаем все фазы при остановке
            set_lpt_data(self.lpt, 0)
            for lbl in self.phase_labels.values():
                lbl.config(text="OFF", bg=COLOR_OFF)
    
    def do_stepping(self):
        """Выполняет шаги с заданной скоростью"""
        if self.running:
            self.current_step = (self.current_step + self.direction) % len(self.sequence)
            self.update_phases()
            self.root.after(self.step_delay, self.do_stepping)

def main():
    setup_logging()
    logging.info("=== Управление шаговым двигателем через LPT ===")
    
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
        app = StepperController(root, lpt)
        
        def on_closing():
            logging.info("Завершение работы...")
            set_lpt_data(lpt, 0)  # Выключить все фазы
            root.destroy()
        
        root.protocol("WM_DELETE_WINDOW", on_closing)
        root.mainloop()
    
    except Exception as e:
        logging.critical(f"Фатальная ошибка: {str(e)}")
        tk.messagebox.showerror("Ошибка", str(e))
    finally:
        try:
            if 'lpt' in locals():
                set_lpt_data(lpt, 0)
        except:
            pass
        logging.info("Программа завершена.")

if __name__ == "__main__":
    if platform.system() != "Windows":
        print("Ошибка: Скрипт работает только в Windows!")
    else:
        main()