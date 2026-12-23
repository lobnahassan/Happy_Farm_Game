import pygame

class Timer:
    """فئة مؤقت زمني لتنفيذ دالة اختيارية بعد انقضاء مدة محددة بالملي ثانية."""

    def __init__(self, duration, func=None):
        self.duration = duration  # مدة المؤقت بالملي ثانية
        self.func = func          # دالة اختيارية تُستدعى عند انتهاء الوقت
        self.start_time = 0
        self.active = False

    def activate(self):
        """تفعيل المؤقت وبدء احتساب الوقت من اللحظة الحالية."""
        self.active = True
        self.start_time = pygame.time.get_ticks()

    def deactivate(self):
        """إيقاف المؤقت وإعادة ضبط وقت البداية."""
        self.active = False
        self.start_time = 0

    def update(self):
        """فحص انقضاء المدة المحددة وتنفيذ الدالة المرتبطة عند انتهاء المؤقت."""
        if not self.active:
            return
        current_time = pygame.time.get_ticks()
        if current_time - self.start_time >= self.duration:
            self.deactivate()
            if self.func:
                self.func()
