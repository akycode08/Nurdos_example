import google.generativeai as genai
import os

class TrendSummarizer:
    """
    Модуль, который объясняет тренды человеческим языком, используя AI.
    AUTO-DETECT VERSION: Сам находит доступную модель.
    """
    
    def __init__(self, api_key=None):
        self.api_key = api_key
        self.model = None
        self.model_name = "Unknown"
        
    def setup(self, api_key):
        """Настройка подключения к Gemini с авто-поиском модели"""
        if api_key:
            try:
                genai.configure(api_key=api_key)
                
                # 1. Получаем список ВСЕХ моделей, доступных для вашего ключа
                available_models = []
                for m in genai.list_models():
                    if 'generateContent' in m.supported_generation_methods:
                        available_models.append(m.name)
                
                print(f"📋 Available models for your key: {available_models}")

                # 2. Список приоритетов (от лучшей к худшей)
                priority_list = [
                    'models/gemini-1.5-flash',
                    'models/gemini-1.5-pro',
                    'models/gemini-1.0-pro',
                    'models/gemini-pro'
                ]
                
                # 3. Выбираем первую совпавшую
                selected_model = None
                for priority in priority_list:
                    if priority in available_models:
                        selected_model = priority
                        break
                
                # Если ничего из списка не нашли, берем первую попавшуюся
                if not selected_model and available_models:
                    selected_model = available_models[0]
                
                if selected_model:
                    self.model_name = selected_model
                    self.model = genai.GenerativeModel(selected_model)
                    print(f"✅ Auto-selected AI Model: {self.model_name}")
                    return True
                else:
                    print("❌ No text generation models found for this API key.")
                    return False
                    
            except Exception as e:
                print(f"Error setting up Gemini: {e}")
                return False
        return False

    def summarize_trend(self, trend_data):
        """
        Анализирует данные тренда и генерирует краткое описание.
        """
        if not self.model:
            return f"⚠️ AI Setup Failed. Could not find a working model for key. (Check terminal for list)"

        # Безопасно получаем тексты и название
        captions = []
        if trend_data.get('videos'):
            captions = [v.caption for v in trend_data['videos'] if v.caption][:10]
            
        hashtags = trend_data.get('name', 'Unknown Trend')
        
        prompt = f"""
        Ты - аналитик TikTok. Проанализируй тренд "{hashtags}".
        Тексты из видео пользователей: {captions}
        
        Твоя задача ответить на 2 вопроса (на русском языке, кратко):
        1. О чем этот тренд? (Суть)
        2. Почему он может стать популярным? (Настроение/Виральность)
        """
        
        try:
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            return f"Error generating summary with {self.model_name}: {str(e)}"