import os
import pygame


class SoundManager:
    """مدير الصوتيات المسؤول عن تشغيل موسيقى الخلفية والمؤثرات الصوتية وضبط مستوى الصوت."""

    def __init__(self):
        # مستويات الصوت الافتراضية (من 0.0 إلى 1.0)
        self.music_vol = 0.5
        self.sfx_vol = 0.7

        self.sounds = {}
        self.current_music = None
        self.sound_dir = os.path.join("graphics", "Sounds")

        # تهيئة نظام الصوت في Pygame إذا لم يكن مفعّلاً
        if not pygame.mixer.get_init():
            try:
                pygame.mixer.init()
            except Exception:
                pass

        # قائمة أسماء ملفات المؤثرات الصوتية (.ogg) المستخدمة في اللعبة
        sfx_names = [
            "MenuClick", "ShopPage", "MarketBuy", "Plant",
            "GardenWater", "well", "Sickle", "ItemPut",
            "BicycleLeaving", "MoneyPickup", "ChickenIdleOne",
            "HenEgg", "15secondsAlarm", "GameWin", "GameOver"
        ]

        # تحميل جميع المؤثرات الصوتية المتوفرة في المجلد وضبط مستوى صوتها
        for name in sfx_names:
            path = os.path.join(self.sound_dir, f"{name}.ogg")
            if os.path.exists(path):
                try:
                    snd = pygame.mixer.Sound(path)
                    snd.set_volume(self.sfx_vol)
                    self.sounds[name] = snd
                except Exception:
                    pass

    def play(self, name):
        """تشغيل مؤثر صوتي محدد لمرة واحدة إذا كان مستوى المؤثرات أكبر من الصفر."""
        if self.sfx_vol > 0 and name in self.sounds:
            self.sounds[name].play()

    def play_music(self, name):
        """تشغيل موسيقى خلفية متكررة (-1) مع تجنب إعادة تشغيلها إذا كانت تعمل بالفعل."""
        if self.current_music == name:
            return
        self.current_music = name
        path = os.path.join(self.sound_dir, f"{name}.ogg")
        if os.path.exists(path):
            try:
                pygame.mixer.music.load(path)
                pygame.mixer.music.set_volume(self.music_vol)
                pygame.mixer.music.play(-1)
            except Exception:
                pass

    def set_music_volume(self, vol):
        """تحديث مستوى صوت الموسيقى وحصره بين 0.0 و 1.0."""
        self.music_vol = max(0.0, min(1.0, round(vol, 2)))
        try:
            pygame.mixer.music.set_volume(self.music_vol)
        except Exception:
            pass

    def set_sfx_volume(self, vol):
        """تحديث مستوى صوت جميع المؤثرات الصوتية وحصره بين 0.0 و 1.0."""
        self.sfx_vol = max(0.0, min(1.0, round(vol, 2)))
        for snd in self.sounds.values():
            snd.set_volume(self.sfx_vol)


# نسخة موحدة (Singleton) تُستورد في جميع ملفات اللعبة
sfx = SoundManager()
