from collections import defaultdict

class TrendFinder:
    """
    Модуль группировки. Превращает список разрозненных видео в 'Тренды'.
    """
    
    def group_by_sound(self, videos):
        """Группирует видео по звуку (Sound ID)"""
        groups = defaultdict(list)
        for video in videos:
            key = video.sound_id if video.sound_id else "unknown"
            if key != "unknown":
                groups[key].append(video)
                
        trends = []
        for sound_id, video_list in groups.items():
            if len(video_list) >= 1: 
                trends.append({
                    'type': 'sound',
                    'id': sound_id,
                    'name': video_list[0].sound_title or "Unknown Sound",
                    'videos': video_list,
                    'count': len(video_list)
                })
        return trends

    def group_by_hashtags(self, videos):
        """Группирует видео по хештегам (Fallback метод)"""
        groups = defaultdict(list)
        
        for video in videos:
            # Берем все хештеги из видео
            for tag in video.hashtags: 
                groups[tag].append(video)
                
        trends = []
        for tag, video_list in groups.items():
            # Считаем трендом, если хештег встречается хотя бы 1 раз
            if len(video_list) >= 1:
                trends.append({
                    'type': 'hashtag',
                    'id': tag,
                    'name': f"#{tag}", 
                    'videos': video_list,
                    'count': len(video_list)
                })
        
        # Сортируем: сначала самые частотные
        return sorted(trends, key=lambda x: x['count'], reverse=True)