 # LPT_STEPPER_FIXED_ENCODING.PY - Исправленная версия с правильной кодировкой
import ctypes
import os
import sys
import logging
import platform
import tkinter as tk
from tkinter import ttk, messagebox

# Установка правильной кодировки для консоли
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

# Конфигурация LPT
LPT_PORT = 0x378  # Стандартный адрес LPT1
DLL_PATHS = [
    r"C:\Users\паша\Desktop\inpout32.dll",
    "inpout32.dll",
    r"C:\Windows\System32\inpout32.dll"
]

# Настройки двигателя
STEPPER_PINS = {
    'A': (2, 0x01),
    'A\'': (3, 0x02),
    'B': (4, 0x04),
    'B\'': (5, 0x08)
}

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

class StepperApp:
    def __init__(self, root):
        self.root = root
        self.lpt = self.load_lpt()
        if not self.lpt:
            messagebox.showerror("Ошибка", "Не удалось загрузить DLL для работы с LPT-портом")
            root.quit()
            return
            
        self.setup_ui()
        self.reset_motor()
        
    def load_lpt(self):
        """Загрузка DLL для работы с LPT"""
        for path in DLL_PATHS:
            if os.path.exists(path):
                try:
                    lpt = ctypes.WinDLL(path)
                    lpt.Out32(LPT_PORT, 0x00)  # Тестовая запись
                    return lpt
                except Exception as e:
                    logging.error(f"Ошибка при загрузке {path}: {str(e)}")
        return None
        
    def setup_ui(self):
        """Настройка графического интерфейса"""
        self.root.title("Управление шаговым двигателем (LPT)")
        self.root.geometry("400x300")
        
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Управление двигателем
        control_frame = ttk.LabelFrame(main_frame, text="Управление двигателем", padding=10)
        control_frame.pack(fill=tk.BOTH, pady=5)
        
        # Режим работы
        ttk.Label(control_frame, text="Режим:").grid(row=0, column=0, sticky='w')
        self.mode_var = tk.StringVar(value="Полный шаг (2 фазы)")
        ttk.Combobox(control_frame, textvariable=self.mode_var, 
                    values=list(STEP_SEQUENCES.keys())).grid(row=0, column=1, sticky='ew')
        
        # Направление
        ttk.Label(control_frame, text="Направление:").grid(row=1, column=0, sticky='w')
        self.dir_var = tk.IntVar(value=1)
        ttk.Radiobutton(control_frame, text="Вперед", variable=self.dir_var, value=1).grid(row=1, column=1, sticky='w')
        ttk.Radiobutton(control_frame, text="Назад", variable=self.dir_var, value=-1).grid(row=1, column=2, sticky='w')
        
        # Скорость
        ttk.Label(control_frame, text="Скорость (мс):").grid(row=2, column=0, sticky='w')
        self.speed_var = tk.IntVar(value=100)
        ttk.Scale(control_frame, from_=10, to=500, variable=self.speed_var).grid(row=2, column=1, columnspan=2, sticky='ew')
        
        # Кнопки управления
        btn_frame = ttk.Frame(control_frame)
        btn_frame.grid(row=3, column=0, columnspan=3, pady=10)
        
        ttk.Button(btn_frame, text="Старт", command=self.start).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Стоп", command=self.stop).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Шаг", command=self.step).pack(side=tk.LEFT, padx=5)
        
        # Статус
        self.status_var = tk.StringVar(value="Готов к работе")
        ttk.Label(main_frame, textvariable=self.status_var).pack(pady=5)
        
        # Обработка закрытия окна
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
    
    def reset_motor(self):
        """Сброс состояния двигателя"""
        self.current_step = 0
        self.running = False
        self.write_lpt(0x00)
        self.status_var.set("Двигатель остановлен")
    
    def write_lpt(self, value):
        """Запись в LPT-порт"""
        try:
            self.lpt.Out32(LPT_PORT, value)
        except Exception as e:
            logging.error(f"Ошибка записи в порт: {str(e)}")
            self.status_var.set("Ошибка записи в порт")
    
    def step(self):
        """Выполнить один шаг"""
        if not self.running and self.lpt:
            sequence = STEP_SEQUENCES[self.mode_var.get()]
            self.current_step = (self.current_step + self.dir_var.get()) % len(sequence)
            self.update_motor()
    
    def start(self):
        """Запуск непрерывного вращения"""
        if not self.running and self.lpt:
            self.running = True
            self.status_var.set("Двигатель работает")
            self.run_motor()
    
    def stop(self):
        """Остановка двигателя"""
        self.running = False
        self.write_lpt(0x00)
        self.status_var.set("Двигатель остановлен")
    
    def run_motor(self):
        """Цикл вращения"""
        if self.running:
            self.step()
            self.root.after(self.speed_var.get(), self.run_motor)
    
    def update_motor(self):
        """Обновление состояния двигателя"""
        sequence = STEP_SEQUENCES[self.mode_var.get()]
        step_data = sequence[self.current_step % len(sequence)]
        value = sum(mask for (_, mask), state in zip(STEPPER_PINS.values(), step_data) if state)
        self.write_lpt(value)
    
    def on_close(self):
        """Обработчик закрытия окна"""
        self.stop()
        self.root.destroy()

def main():
    # Настройка логгирования
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        filename='lpt_stepper.log',
        encoding='utf-8'
    )
    
    # Проверка системы
    if platform.system() != "Windows":
        print("Эта программа работает только в Windows!")
        return
    
    if not ctypes.windll.shell32.IsUserAnAdmin():
        print("Требуются права администратора!")
        return
    
    # Запуск приложения
    root = tk.Tk()
    app = StepperApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
