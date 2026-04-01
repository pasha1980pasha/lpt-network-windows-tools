# LPT.PY - Управление параллельным портом (LPT)
import ctypes
import os
import sys
import time
import logging
import platform  # Добавлен отсутствующий импорт

# Конфигурация
LPT_PORT = 0x378  # Стандартный адрес LPT1
DLL_PATH = r"C:\Users\паша\Desktop\inpout32.dll"  # Полный путь к DLL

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
        test_load.Out32(LPT_PORT, 0x00)
        return True
    except Exception as e:
        logging.error(f"Ошибка загрузки DLL: {str(e)}")
        return False

def test_port(lpt):
    """Тестирование порта"""
    try:
        logging.info("Тестирование порта...")
        patterns = [0x01, 0x03, 0x07, 0x0F, 0x1F, 0x3F, 0x7F, 0xFF]
        
        for value in patterns:
            lpt.Out32(LPT_PORT, value)
            logging.info(f"Отправлено: 0x{value:02X} ({bin(value)})")
            time.sleep(0.3)
            
        lpt.Out32(LPT_PORT, 0x00)
        logging.info("Все линии выключены")
        return True
    except Exception as e:
        logging.error(f"Ошибка тестирования: {str(e)}")
        return False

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
        
        if test_port(lpt):
            logging.info("Тест пройден успешно!")
        else:
            logging.error("Тест не пройден")
            
    except Exception as e:
        logging.critical(f"Фатальная ошибка: {str(e)}")
    finally:
        input("\nНажмите Enter для выхода...")

if __name__ == "__main__":
    if platform.system() != "Windows":
        print("Ошибка: Скрипт работает только в Windows!")
    else:
        main()
