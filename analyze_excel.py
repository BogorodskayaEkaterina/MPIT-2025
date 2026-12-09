import pandas as pd
import re
import numpy as np
from collections import defaultdict
import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from threading import Thread


class DialogStatusAnalyzer:
    def __init__(self, status_rules_file=None):
        if status_rules_file:
            self.status_rules = self.load_status_rules(status_rules_file)
        else:
            self.status_rules = self.get_default_rules()
        self.patterns = self.compile_patterns()
        
    def load_status_rules(self, file_path):
        # Загружает правила присвоения статусов из файла ТЗ
        try:
            df = pd.read_excel(file_path, sheet_name='ТЗ')
            
            # Находим правильные столбцы
            status_col = None
            result_col = None
            
            for col in df.columns:
                if 'статус' in str(col).lower() or 'ольга' in str(col).lower():
                    status_col = col
                if 'result' in str(col).lower() or 'результат' in str(col).lower():
                    result_col = col
            
            if status_col is None or result_col is None:
                status_col = df.columns[1]
                result_col = df.columns[2]
            
            # Группируем правила по статусам
            status_rules = defaultdict(list)
            
            for idx, row in df.iterrows():
                if pd.notna(row[status_col]) and pd.notna(row[result_col]):
                    status = str(row[status_col]).strip()
                    rule = str(row[result_col]).strip()
                    
                    if status and rule and 'статус' not in status.lower() and 'result' not in rule.lower():
                        status_rules[status].append(rule)
            
            return dict(status_rules)
            
        except Exception as e:
            print(f'Ошибка при загрузке файла правил: {e}')
            return self.get_default_rules()
    
    def get_default_rules(self):
        # Возвращает стандартные правила если файл недоступен
        default_rules = {
            'угроза оттока подтверждена': [
                'нет', 'не планирую', 'не буду', 'отказываюсь', 'не хочу', 'не нужно',
                'сомневаюсь', 'не уверен', 'не знаю', 'подумаю', 'дорого', 'цена',
                'стоимость', 'качество', 'плохо', 'не устраивает', 'тариф', 'услуги'
            ],
            'угроза оттока не подтверждена': [
                'да', 'конечно', 'планирую', 'буду', 'остаюсь', 'продолжаю',
                'устраивает', 'хорошо', 'нормально', 'пользуюсь'
            ],
            'угроза оттока не подтверждена, работает только на входящих / смс': [
                'входящие', 'смс', 'только для'
            ],
            'угроза оттока не подтверждена, только для работы оборудования': [
                'оборудование', 'прибор', 'терминал', 'касса'
            ],
            'обновить контактные данные': [
                'номер', 'телефон', 'позвоните'
            ]
        }
        return default_rules
    
    def compile_patterns(self):
        # Компилирует регулярные выражения для анализа диалогов
        patterns = {
            'угроза_оттока_подтверждена': [
                (r'\b(нет|не\s+планирую|не\s+буду|отказываюсь|не\s+хочу|не\s+нужно?)\b', 'отрицание'),
                (r'\b(сомневаюсь|не\s+уверен|не\s+знаю|подумаю)\b', 'неуверенность'),
                (r'\b(дорог[оаи]|цен[аы]|стоимость)\b', 'цена'),
                (r'\b(качеств[оа]|плох[аои]|не\s+устраивает)\b', 'качество'),
                (r'\b(тариф[ау]?|услуг[аи])\b', 'тариф/услуги')
            ],
            'угроза_оттока_не_подтверждена': [
                (r'\b(да|конечно|планирую|буду|остаюсь)\b', 'согласие'),
                (r'\b(вс[её]\s+устраивает|хорошо|нормально)\b', 'удовлетворенность'),
                (r'\b(пользуюсь|продолжаю)\b', 'продолжение')
            ],
            'для_оборудования': [
                (r'\b(оборудован[ияе]|прибор[аы]|терминал[аы]|касс[аы])\b', 'оборудование'),
                (r'\b(сим\s*карт[аы]|симкарт[аы])\b', 'сим-карты'),
                (r'\b(стоит\s+в|установлен[аоы]?)\b', 'установка')
            ],
            'для_входящих': [
                (r'\b(входящ[ие]|смс|сообщен[ия])\b', 'входящие/смс'),
                (r'\b(только\s+для|принимаю|звонк[иа])\b', 'ограничение')
            ],
            'проблемы_распознавание': [
                (r'\b(не\s+слышно|проблем[аы]|связ[ьи])\b', 'проблемы связи'),
                (r'\b(робот|программ[аы])\b', 'робот')
            ],
            'получен_номер': [
                (r'\b(\d{3}.*\d{3}.*\d{2}.*\d{2}|\d{10,11})\b', 'номер телефона'),
                (r'\b(номер|телефон|позвоните)\b', 'упоминание номера')
            ],
            'недозвон': [
                (r'\b(автоответчик|занят|перезвоните)\b', 'недоступность'),
                (r'\b(тишин[аы]|не\s+отвечает)\b', 'нет ответа')
            ]
        }
        
        compiled_patterns = {}
        for category, pattern_list in patterns.items():
            compiled_patterns[category] = [(re.compile(pattern[0], re.IGNORECASE), pattern[1]) for pattern in pattern_list]
        
        return compiled_patterns
    
    def extract_human_responses(self, dialog_text):
        # Извлекает ответы человека из диалога
        if pd.isna(dialog_text):
            return []
        
        responses = []
        lines = str(dialog_text).split(';')
        
        for line in lines:
            line = line.strip()
            if line.lower().startswith('human:'):
                response = line[6:].strip()
                if response:
                    responses.append(response)
        
        return responses
    
    def find_key_phrases(self, responses, patterns):
        # Находит конкретные фразы в ответах
        key_phrases = []
        
        for pattern, desc in patterns:
            for response in responses:
                response_lower = response.lower()
                matches = pattern.findall(response_lower)
                if matches:
                    for match in matches:
                        if isinstance(match, tuple):
                            match_str = match[0] if match else ""
                        else:
                            match_str = match
                        
                        if match_str:
                            # Находим оригинальную фразу из ответа
                            words = response.split()
                            for i in range(len(words)):
                                phrase = ' '.join(words[i:i+3]).lower()
                                if match_str in phrase:
                                    original_phrase = ' '.join(words[i:i+3])
                                    if original_phrase not in key_phrases:
                                        key_phrases.append(original_phrase)
                                    break
        
        return key_phrases
    
    def analyze_responses(self, responses):
        # Анализирует ответы человека и определяет статус с конкретными фразами
        if not responses:
            return 'недозвон', []
        
        all_responses = ' '.join(responses).lower()
        key_phrases = []
        
        # Проверка на недозвон
        if len(responses) == 0 or all(len(r.strip()) < 3 for r in responses):
            return 'недозвон', ['короткие или отсутствующие ответы']
        
        # Проверка на получение номера ЛПР
        phone_patterns = self.patterns['получен_номер']
        phone_phrases = self.find_key_phrases(responses, phone_patterns)
        if phone_phrases:
            return 'обновить контактные данные', phone_phrases
        
        # Проверка на оборудование
        equipment_patterns = self.patterns['для_оборудования']
        equipment_phrases = self.find_key_phrases(responses, equipment_patterns)
        if len(equipment_phrases) >= 2:
            return 'угроза оттока не подтверждена, только для работы оборудования', equipment_phrases
        
        # Проверка на входящие
        incoming_patterns = self.patterns['для_входящих']
        incoming_phrases = self.find_key_phrases(responses, incoming_patterns)
        if incoming_phrases:
            return 'угроза оттока не подтверждена, работает только на входящих / смс', incoming_phrases
        
        # Проверка на проблемы с распознаванием
        problem_patterns = self.patterns['проблемы_распознавание']
        problem_phrases = self.find_key_phrases(responses, problem_patterns)
        if problem_phrases:
            return 'угроза оттока не подтверждена', problem_phrases
        
        # Основная классификация
        positive_patterns = self.patterns['угроза_оттока_не_подтверждена']
        negative_patterns = self.patterns['угроза_оттока_подтверждена']
        
        positive_phrases = self.find_key_phrases(responses, positive_patterns)
        negative_phrases = self.find_key_phrases(responses, negative_patterns)
        
        if positive_phrases and not negative_phrases:
            return 'угроза оттока не подтверждена', positive_phrases
        elif negative_phrases and not positive_phrases:
            return 'угроза оттока подтверждена', negative_phrases
        elif positive_phrases and negative_phrases:
            if len(positive_phrases) > len(negative_phrases):
                return 'угроза оттока не подтверждена', positive_phrases
            else:
                return 'угроза оттока подтверждена', negative_phrases
        
        return 'угроза оттока не определена', []
    
    def process_dialogs(self, df):
        # Обрабатывает DataFrame с диалогами
        if df.empty:
            return df
        
        # Создаем копию исходного DataFrame
        result_df = df.copy()
        
        # Добавляем столбцы с верными статусами и ключевыми ответами
        correct_statuses = []
        key_responses = []
        
        total_rows = len(result_df)
        
        for idx, row in enumerate(result_df.iterrows()):
            index, data = row
            dialog_text = data['call_transcript'] if 'call_transcript' in data else ''
            responses = self.extract_human_responses(dialog_text)
            correct_status, phrases = self.analyze_responses(responses)
            correct_statuses.append(correct_status)
            
            # Формируем текст для столбца ключевых ответов
            if phrases:
                key_responses.append('; '.join(phrases))
            else:
                key_responses.append('нет ключевых фраз')
        
        # Заполняем существующий столбец "Верный статус"
        if 'Верный статус (нужно заполнить)' in result_df.columns:
            result_df['Верный статус (нужно заполнить)'] = correct_statuses
        else:
            result_df['Верный статус (нужно заполнить)'] = correct_statuses
        
        # Добавляем новый столбец с ключевыми ответами
        result_df['Ключевые ответы'] = key_responses
        
        return result_df


class AnalysisApp:
    def __init__(self, root):
        self.root = root
        self.root.title('Авто-Анализ разговоров')
        self.root.geometry('800x500')
        
        self.analyzer = None
        self.df = None
        self.result_df = None
        
        self.setupUi()
    
    def setupUi(self):
        # Создает пользовательский интерфейс
        # Основной фрейм
        main_frame = ttk.Frame(self.root, padding='20')
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Заголовок
        title_label = ttk.Label(main_frame, text='Авто-Анализ разговоров', 
                               font=('Arial', 16, 'bold'))
        title_label.pack(pady=(0, 20))
        
        # Фрейм для выбора файлов
        file_selection_frame = ttk.Frame(main_frame)
        file_selection_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Файл логики статусов
        status_frame = ttk.Frame(file_selection_frame)
        status_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(status_frame, text='Файл логики статусов: ', 
                 font=('Arial', 10)).pack(anchor=tk.W)
        
        status_file_frame = ttk.Frame(status_frame)
        status_file_frame.pack(fill=tk.X, pady=(5, 0))
        
        self.status_file_entry = ttk.Entry(status_file_frame, state='readonly')
        self.status_file_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        ttk.Button(status_file_frame, text='Обзор', 
                  command=self.load_rules_file).pack(side=tk.RIGHT)
        
        # Файл с диалогами
        dialog_frame = ttk.Frame(file_selection_frame)
        dialog_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(dialog_frame, text='Файл с диалогами: ', 
                 font=('Arial', 10)).pack(anchor=tk.W)
        
        dialog_file_frame = ttk.Frame(dialog_frame)
        dialog_file_frame.pack(fill=tk.X, pady=(5, 0))
        
        self.dialog_file_entry = ttk.Entry(dialog_file_frame, state='readonly')
        self.dialog_file_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        ttk.Button(dialog_file_frame, text='Обзор', 
                  command=self.load_dialogs_file).pack(side=tk.RIGHT)
        
        # Разделительная линия
        separator = ttk.Separator(main_frame, orient='horizontal')
        separator.pack(fill=tk.X, pady=20)
        
        # Кнопка обработки
        self.process_button = ttk.Button(main_frame, text='Обработать данные', 
                                        command=self.start_processing, 
                                        state='disabled')
        self.process_button.pack(pady=10)
        
        # Кнопка сохранения
        self.save_button = ttk.Button(main_frame, text='Сохранить результаты', 
                                     command=self.save_results, 
                                     state='disabled')
        self.save_button.pack(pady=10)
        
        # Информация о выборе файлов
        self.file_info_label = ttk.Label(main_frame, text='Выберите файлы для начала работы', 
                                        foreground='gray')
        self.file_info_label.pack(pady=(0, 20))
        
        # Статус обработки
        self.status_label = ttk.Label(main_frame, text='', foreground='green')
        self.status_label.pack(pady=(10, 0))

    def load_rules_file(self):
        # Загружает файл с правилами
        file_path = filedialog.askopenfilename(
            title='Выберите файл с правилами статусов',
            filetypes=[('Excel files', '*.xlsx'), ('All files', '*.*')]
        )
        if file_path:
            try:
                self.analyzer = DialogStatusAnalyzer(file_path)
                self.status_file_entry.config(state='normal')
                self.status_file_entry.delete(0, tk.END)
                self.status_file_entry.insert(0, os.path.basename(file_path))
                self.status_file_entry.config(state='readonly')
                self.update_file_info()
            except Exception as e:
                messagebox.showerror('Ошибка', f'Не удалось загрузить файл: {e}')
    

    def load_dialogs_file(self):
        # Загружает файл с диалогами
        file_path = filedialog.askopenfilename(
            title='Выберите файл с диалогами',
            filetypes=[('Excel files', '*.xlsx'), ('All files', '*.*')]
        )
        if file_path:
            try:
                self.df = pd.read_excel(file_path, sheet_name='Sheet1')
                self.dialog_file_entry.config(state='normal')
                self.dialog_file_entry.delete(0, tk.END)
                self.dialog_file_entry.insert(0, os.path.basename(file_path))
                self.dialog_file_entry.config(state='readonly')
                self.update_file_info()

            except Exception as e:
                messagebox.showerror('Ошибка', f'Не удалось загрузить файл диалогов: {e}')
    

    def update_file_info(self):
        # Обновляет информацию о загруженных файлах
        if hasattr(self, 'analyzer') and self.df is not None:
            self.file_info_label.config(text="Файлы загружены. Нажмите 'Обработать данные'")
            self.process_button.config(state='normal')
        else:
            self.file_info_label.config(text='Выберите файлы для начала работы')
            self.process_button.config(state='disabled')
    

    def start_processing(self):
        # Запускает обработку в отдельном потоке
        if self.df is None:
            messagebox.showerror('Ошибка', 'Сначала загрузите файл с диалогами!')
            return
        
        if self.analyzer is None:
            self.analyzer = DialogStatusAnalyzer()
            messagebox.showinfo('Информация', 'Используются стандартные правила')
        
        # Блокируем кнопки
        self.process_button.config(state='disabled')
        self.save_button.config(state='disabled')
        self.status_label.config(text='Обработка данных...', foreground='blue')
        
        # Запускаем обработку в отдельном потоке
        thread = Thread(target=self.process_data)
        thread.daemon = True
        thread.start()
    
    def process_data(self):
        # Обрабатывает данные (выполняется в отдельном потоке)
        try:
            self.result_df = self.analyzer.process_dialogs(self.df)
            
            # Обновляем UI после завершения обработки
            self.root.after(0, self.on_processing_complete)
            
        except Exception as e:
            self.root.after(0, lambda: self.on_processing_error(e))
    
    def on_processing_complete(self):
        # Вызывается при завершении обработки
        self.status_label.config(text='Обработка завершена успешно!', foreground='green')
        self.save_button.config(state='normal')
        self.process_button.config(state='normal')
        
        
    def on_processing_error(self, error):
        # Вызывается при ошибке обработки
        self.status_label.config(text='Ошибка обработки!', foreground='red')
        self.process_button.config(state='normal')
        messagebox.showerror('Ошибка', f'Произошла ошибка при обработке: {error}')
    

    def save_results(self):
        # Сохраняет результаты в файл
        if self.result_df is None:
            messagebox.showerror('Ошибка', 'Нет данных для сохранения!')
            return
        
        file_path = filedialog.asksaveasfilename(
            title='Сохранить результаты',
            defaultextension='.xlsx',
            filetypes=[('Excel files', '*.xlsx'), ('All files', '*.*')]
        )
        
        if file_path:
            try:
                self.result_df.to_excel(file_path, index=False)
                self.status_label.config(text=f'Результаты сохранены в: {os.path.basename(file_path)}', 
                                       foreground='green')
                messagebox.showinfo('Успеx', f'Результаты сохранены в файл:\n{file_path}')
                
            except Exception as e:
                self.status_label.config(text='Ошибка сохранения!', foreground='red')
                messagebox.showerror('Ошибка', f'Не удалось сохранить файл: {e}')


def main():
    root = tk.Tk()
    app = AnalysisApp(root)
    root.mainloop()


if __name__ == '__main__':
    main()