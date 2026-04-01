# LPT.PY - Управление параллельным портом (LPT)
import ctypes
import os
import sys
import time
import logging
import platform

# Конфигурация
LPT_PORT = 0x378  # Стандартный адрес LPT1
DLL_PATH = r"C:\Users\паша\Desktop\inpout32.dll"  # Полный путь к DLL

# Маска для светодиодов (каждый бит соответствует светодиоду)
LED_MASKS = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40]

# Текущее состояние светодиодов (изначально все выключены)
led_states = [False] * len(LED_MASKS)  # Список булевых значений для каждого светодиода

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

def main():
    setup_logging()
    logging.info("=== Управление LPT-портом ===")

    if not is_admin():
        logging.error("Требуются права администратора!")
        return

    if not check_dll():
        logging.error("Не удалось инициализировать драйвер")
        logging.info("Проверьте:")
        logging.info("1. Разрядность Python и DLL (должны совпадать)")
        logging.info("2. Файл не заблокирован Windows")
        logging.info(f"3. DLL находится по пути: {DLL_PATH}")
        return

    try:
        lpt = ctypes.WinDLL(DLL_PATH)
        logging.info(f"Драйвер загружен: {os.path.basename(DLL_PATH)}")
        logging.info(f"Адрес порта: 0x{LPT_PORT:X}")

        current_port_value = 0  # Текущее значение порта LPT

        while True:
            try:
                led_number = input("Введите номер светодиода (1-7, или 'q' для выхода): ")
                if led_number.lower() == 'q':
                    break  # Выход из цикла

                led_number = int(led_number) - 1  # Преобразование в индекс (0-6)

                if 0 <= led_number < len(LED_MASKS):
                    # Инвертируем состояние светодиода
                    led_states[led_number] = not led_states[led_number]

                    # Обновляем значение порта LPT на основе состояний светодиодов
                    current_port_value = 0
                    for i, state in enumerate(led_states):
                        if state:
                            current_port_value |= LED_MASKS[i]

                    set_lpt_data(lpt, current_port_value)
                else:
                    print("Неверный номер светодиода. Введите число от 1 до 7.")

            except ValueError:
                print("Неверный ввод. Введите число от 1 до 7 или 'q' для выхода.")

    except Exception as e:
        logging.critical(f"Фатальная ошибка: {str(e)}")
    finally:
        # Выключаем все светодиоды перед выходом
        if 'lpt' in locals():
            set_lpt_data(lpt, 0)
        input("\nНажмите Enter для выхода...")

if __name__ == "__main__":
    if platform.system() != "Windows":
        print("Ошибка: Скрипт работает только в Windows!")
    else:
        main()