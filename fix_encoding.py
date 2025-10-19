import os
import sys

def check_file_encoding_simple(file_path):
    """Простая проверка файла на UTF-8"""
    try:
        # Попытка открыть как UTF-8
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return True, "UTF-8"
    except UnicodeDecodeError:
        try:
            # Попытка открыть как UTF-8 с BOM
            with open(file_path, 'r', encoding='utf-8-sig') as f:
                content = f.read()
            return True, "UTF-8-BOM"
        except UnicodeDecodeError:
            return False, "NOT-UTF-8"

def scan_problematic_files():
    """Поиск файлов с проблемной кодировкой"""
    print("🔍 ПОИСК ФАЙЛОВ С ПРОБЛЕМНОЙ КОДИРОВКОЙ...")
    
    problematic_files = []
    
    for root, dirs, files in os.walk('.'):
        for file in files:
            if file.endswith('.py'):
                file_path = os.path.join(root, file)
                is_utf8, encoding = check_file_encoding_simple(file_path)
                
                if is_utf8:
                    print(f"✅ {file_path}: {encoding}")
                else:
                    print(f"❌ {file_path}: {encoding}")
                    problematic_files.append(file_path)
    
    return problematic_files

def convert_to_utf8(file_path):
    """Конвертация файла в UTF-8"""
    try:
        # Чтение в бинарном режиме для определения кодировки
        with open(file_path, 'rb') as f:
            raw_content = f.read()
        
        # Попытка различных кодировок
        encodings_to_try = ['utf-8', 'utf-8-sig', 'cp1251', 'windows-1251', 'latin-1']
        
        for encoding in encodings_to_try:
            try:
                content = raw_content.decode(encoding)
                print(f"   Обнаружена кодировка: {encoding}")
                
                # Сохранение в UTF-8
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                
                print(f"   ✅ Файл переконвертирован в UTF-8")
                return True
                
            except UnicodeDecodeError:
                continue
        
        print(f"   ⚠ Не удалось определить кодировку")
        return False
        
    except Exception as e:
        print(f"   ❌ Ошибка конвертации: {e}")
        return False

if __name__ == "__main__":
    problematic = scan_problematic_files()
    
    if problematic:
        print(f"\n⚠ Найдено проблемных файлов: {len(problematic)}")
        
        for file_path in problematic:
            print(f"\n🔄 Исправление: {file_path}")
            convert_to_utf8(file_path)
    else:
        print("\n🎉 Все файлы в правильной кодировке UTF-8!")