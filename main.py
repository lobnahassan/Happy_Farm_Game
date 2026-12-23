import os
import sys
import ctypes
import pygame

# ضبط وعي النظام بدقة الشاشة (DPI) في ويندوز لمنع انحراف إحداثيات النقر
if os.name == "nt":
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

from setting import *
from audio import sfx
from levels.level1 import Level
from levels.level2 import Level2
from levels.levels3 import Level3


class Game:
    """الفئة الرئيسية لإدارة نافذة اللعبة، القوائم، الخريطة، والانتقال بين المستويات الثلاثة."""

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Happy Farm")
        self.clock = pygame.time.Clock()

        # --- 1. حالات اللعبة والخلفيات ---
        self.game_state = "menu"  # الحالات: "menu" | "map" | "playing"
        self.menu_bg = self._load_full_bg(("menu.jpg", "menu.png"))
        self.maps = {
            1: self._load_full_bg(("map1.jpg", "map.jpg")),
            2: self._load_full_bg(("map2.jpg", "map1.jpg")),
            3: self._load_full_bg(("map3.jpg", "map2.jpg", "map1.jpg")),
        }

        # --- 2. اللوحات المنبثقة (الإعدادات، حول اللعبة، الصوت) ---
        self.panel_size = (560, 420)
        self.option_img = self._load_panel("option.png", self.panel_size)
        self.about_img = self._load_panel("about.png", self.panel_size)
        self.audio_img = self._load_panel("audio.png", self.panel_size)
        self.panel_rect = pygame.Rect(0, 0, *self.panel_size)
        self.panel_rect.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)

        # --- 3. مناطق النقر لأزرار القائمة الرئيسية ---
        self.play_btn_rect    = pygame.Rect(int(SCREEN_WIDTH * 0.48), int(SCREEN_HEIGHT * 0.68), int(SCREEN_WIDTH * 0.27), int(SCREEN_HEIGHT * 0.12))
        self.options_btn_rect = pygame.Rect(int(SCREEN_WIDTH * 0.390), int(SCREEN_HEIGHT * 0.80), int(SCREEN_WIDTH * 0.145), int(SCREEN_HEIGHT * 0.13))
        self.exit_btn_rect    = pygame.Rect(int(SCREEN_WIDTH * 0.545), int(SCREEN_HEIGHT * 0.80), int(SCREEN_WIDTH * 0.155), int(SCREEN_HEIGHT * 0.13))

        # --- 4. مناطق النقر داخل اللوحات المنبثقة ---
        px, py, pw, ph = self.panel_rect
        self.opt_audio_rect  = pygame.Rect(px + int(pw * 0.60), py + int(ph * 0.33), int(pw * 0.26), int(ph * 0.14))
        self.opt_about_rect  = pygame.Rect(px + int(pw * 0.60), py + int(ph * 0.54), int(pw * 0.26), int(ph * 0.14))
        self.panel_back_rect = pygame.Rect(px + int(pw * 0.33), py + int(ph * 0.77), int(pw * 0.34), int(ph * 0.15))

        # --- 5. أشرطة التحكم بمستوى الصوت وأيقوناتها ---
        self.music_bar_rect  = pygame.Rect(px + int(pw * 0.495), py + int(ph * 0.432), int(pw * 0.362), int(ph * 0.046))
        self.sfx_bar_rect    = pygame.Rect(px + int(pw * 0.495), py + int(ph * 0.635), int(pw * 0.362), int(ph * 0.046))
        self.music_icon_rect = pygame.Rect(px + int(pw * 0.140), py + int(ph * 0.405), 40, 40)
        self.sfx_icon_rect   = pygame.Rect(px + int(pw * 0.140), py + int(ph * 0.608), 40, 40)

        self.dragging_slider = None  # "music" | "sfx" | None
        self.menu_popup = None       # None | "options" | "about" | "audio"
        self.btn_font = pygame.font.SysFont("Arial", 32, bold=True)

        # بدء موسيقى القائمة الرئيسية
        sfx.play_music("MenuMusic")

        # --- 6. مراكز أزرار المراحل على الخريطة ---
        self.lvl1_center = (int(SCREEN_WIDTH * 0.296), int(SCREEN_HEIGHT * 0.681))
        self.lvl2_center = (int(SCREEN_WIDTH * 0.562), int(SCREEN_HEIGHT * 0.635))
        self.lvl3_center = (int(SCREEN_WIDTH * 0.742), int(SCREEN_HEIGHT * 0.383))

        # --- 7. بيانات حفظ التقدم بين المستويات ---
        self.saved_money = 0
        self.saved_score = 0
        self.saved_crops = ["pumpkin"]
        self.saved_props = []
        self.saved_placed_props = []
        self.saved_house = 1

        self.level = None
        self.unlocked_level = 1

    # ------------------------------------------------------------------
    # دوال تحميل الرسوميات وشاشة التحميل
    # ------------------------------------------------------------------
    def _load_full_bg(self, filenames):
        """تحميل صورة خلفية كاملة وضبط مقاسها لتطابق أبعاد الشاشة."""
        for name in filenames:
            path = os.path.join("graphics", name)
            if os.path.exists(path):
                img = pygame.image.load(path).convert()
                return pygame.transform.smoothscale(img, (SCREEN_WIDTH, SCREEN_HEIGHT))
        return None

    def _load_panel(self, filename, size):
        """تحميل صورة لوحة واجهة مع تنظيف الخلفية الشفافة وقص الحواف الزائدة."""
        path = os.path.join("graphics", filename)
        if os.path.exists(path):
            img = pygame.image.load(path).convert_alpha()
            w, h = img.get_size()
            for x in range(w):
                for y in range(h):
                    r, g, b, a = img.get_at((x, y))
                    if a < 180 or (abs(r - g) < 12 and abs(g - b) < 12 and r < 110):
                        img.set_at((x, y), (0, 0, 0, 0))
            crop_rect = img.get_bounding_rect()
            if crop_rect.width > 0 and crop_rect.height > 0:
                img = img.subsurface(crop_rect)
            return pygame.transform.smoothscale(img, size)
        return None

    def _show_loading(self):
        """عرض رسالة تحميل سريعة أثناء تجهيز بيانات المستوى."""
        overlay = pygame.Surface((320, 80), pygame.SRCALPHA)
        pygame.draw.rect(overlay, (245, 215, 165, 245), (0, 0, 320, 80), border_radius=18)
        pygame.draw.rect(overlay, WOOD_DARK, (0, 0, 320, 80), 4, border_radius=18)
        self.screen.blit(overlay, (SCREEN_WIDTH // 2 - 160, SCREEN_HEIGHT // 2 - 40))
        txt = self.btn_font.render("Loading...", True, WOOD_DARK)
        self.screen.blit(txt, txt.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)))
        pygame.display.update()

    # ------------------------------------------------------------------
    # إدارة تشغيل المستويات وحفظ التقدم
    # ------------------------------------------------------------------
    def _start_level(self, lvl_num):
        """بدء المستوى المطلوب وتمرير الرصيد والمشتريات المحفوظة إليه."""
        self._show_loading()
        if lvl_num == 1:
            self.level = Level(level_num=1)
        elif lvl_num == 2:
            self.level = Level2(self.saved_money, self.saved_score, self.saved_crops, self.saved_props, self.saved_house, self.saved_placed_props)
        else:
            self.level = Level3(self.saved_money, self.saved_score, self.saved_crops, self.saved_props, self.saved_house, self.saved_placed_props)
        self.game_state = "playing"
        sfx.play_music(f"GameMusic{lvl_num}")

    def _save_level_progress(self):
        """حفظ النقود والمحاصيل والعناصر المشتراة عند الفوز بالمستوى."""
        self.saved_money = self.level.money
        self.saved_crops = list(self.level.unlocked_crops)
        self.saved_props = list(self.level.bought_props)
        self.saved_placed_props = list(getattr(self.level, "placed_props", []))
        self.saved_house = self.level.house_level

    def _reset_progress(self):
        """إعادة ضبط التقدم إلى البداية بعد إنهاء المستوى الثالث."""
        self.saved_money = 0
        self.saved_score = 0
        self.saved_crops = ["pumpkin"]
        self.saved_props = []
        self.saved_placed_props = []
        self.saved_house = 1
        self.unlocked_level = 1

    # ------------------------------------------------------------------
    # دوال الرسم (القائمة الرئيسية والخريطة)
    # ------------------------------------------------------------------
    def draw_menu(self):
        """رسم شاشة البداية واللوحات المنبثقة (الإعدادات / الصوت / حول اللعبة)."""
        if self.menu_bg:
            self.screen.blit(self.menu_bg, (0, 0))
        else:
            self.screen.fill((118, 178, 56))

        if self.menu_popup in ("options", "about", "audio"):
            dim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            dim.fill((0, 0, 0, 120))
            self.screen.blit(dim, (0, 0))

            if self.menu_popup == "options" and self.option_img:
                self.screen.blit(self.option_img, self.panel_rect)
            elif self.menu_popup == "about" and self.about_img:
                self.screen.blit(self.about_img, self.panel_rect)
            elif self.menu_popup == "audio" and self.audio_img:
                self.screen.blit(self.audio_img, self.panel_rect)

                for bar_rect, vol, icon_rect in (
                    (self.music_bar_rect, sfx.music_vol, self.music_icon_rect),
                    (self.sfx_bar_rect, sfx.sfx_vol, self.sfx_icon_rect),
                ):
                    # تعبئة الشريط الذهبي حسب مستوى الصوت الحالي
                    fill_w = int((bar_rect.width - 4) * vol)
                    if fill_w > 0:
                        pygame.draw.rect(
                            self.screen, (245, 190, 45),
                            (bar_rect.x + 2, bar_rect.y + 2, fill_w, bar_rect.height - 4),
                            border_radius=10
                        )
                    # مقبض السحب الدائري
                    knob_x = bar_rect.x + 4 + int((bar_rect.width - 8) * vol)
                    pygame.draw.circle(self.screen, (255, 225, 110), (knob_x, bar_rect.centery), 10)
                    pygame.draw.circle(self.screen, WOOD_DARK, (knob_x, bar_rect.centery), 10, 2)

                    # خط الكتم الأحمر المائل عند وصول الصوت للصفر
                    if vol <= 0.01:
                        pygame.draw.line(
                            self.screen, (215, 45, 45),
                            (icon_rect.left + 4, icon_rect.bottom - 4),
                            (icon_rect.right - 4, icon_rect.top + 4), 4
                        )

    def draw_map(self):
        """رسم خريطة المراحل المناسبة لآخر مستوى مفتوح."""
        active_map = self.maps.get(min(3, self.unlocked_level)) or self.maps.get(1)
        if active_map:
            self.screen.blit(active_map, (0, 0))
        else:
            self.screen.fill((118, 178, 56))

    # ------------------------------------------------------------------
    # الحلقة الرئيسية للعبة ومعالجة المدخلات
    # ------------------------------------------------------------------
    def run(self):
        """الحلقة الرئيسية التي تستقبل مدخلات المستخدم وتحدّث الشاشة بمعدل 60 إطاراً/ثانية."""
        while True:
            dt = self.clock.tick(60) / 1000.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                # --- أ) مدخلات القائمة الرئيسية ---
                if self.game_state == "menu":
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        mpos = event.pos
                        if self.menu_popup == "options":
                            if self.opt_audio_rect.collidepoint(mpos):
                                sfx.play("MenuClick")
                                self.menu_popup = "audio"
                            elif self.opt_about_rect.collidepoint(mpos):
                                sfx.play("MenuClick")
                                self.menu_popup = "about"
                            elif self.panel_back_rect.collidepoint(mpos):
                                sfx.play("MenuClick")
                                self.menu_popup = None
                        elif self.menu_popup == "audio":
                            if self.music_bar_rect.inflate(16, 16).collidepoint(mpos):
                                self.dragging_slider = "music"
                                ratio = (mpos[0] - self.music_bar_rect.left) / max(1, self.music_bar_rect.width)
                                sfx.set_music_volume(ratio)
                            elif self.sfx_bar_rect.inflate(16, 16).collidepoint(mpos):
                                self.dragging_slider = "sfx"
                                ratio = (mpos[0] - self.sfx_bar_rect.left) / max(1, self.sfx_bar_rect.width)
                                sfx.set_sfx_volume(ratio)
                                sfx.play("MenuClick")
                            elif self.panel_back_rect.collidepoint(mpos):
                                sfx.play("MenuClick")
                                self.menu_popup = "options"
                        elif self.menu_popup == "about":
                            if self.panel_back_rect.collidepoint(mpos):
                                sfx.play("MenuClick")
                                self.menu_popup = "options"
                        else:
                            if self.play_btn_rect.collidepoint(mpos):
                                sfx.play("MenuClick")
                                self.game_state = "map"
                            elif self.options_btn_rect.collidepoint(mpos):
                                sfx.play("MenuClick")
                                self.menu_popup = "options"
                            elif self.exit_btn_rect.collidepoint(mpos):
                                sfx.play("MenuClick")
                                pygame.time.delay(180)
                                pygame.quit()
                                sys.exit()
                    elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                        self.dragging_slider = None
                    elif event.type == pygame.MOUSEMOTION and self.menu_popup == "audio" and self.dragging_slider:
                        mpos = event.pos
                        if self.dragging_slider == "music":
                            ratio = (mpos[0] - self.music_bar_rect.left) / max(1, self.music_bar_rect.width)
                            sfx.set_music_volume(ratio)
                        elif self.dragging_slider == "sfx":
                            ratio = (mpos[0] - self.sfx_bar_rect.left) / max(1, self.sfx_bar_rect.width)
                            sfx.set_sfx_volume(ratio)
                    elif event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE) and self.menu_popup is None:
                        sfx.play("MenuClick")
                        self.game_state = "map"
                    continue

                # --- ب) مدخلات خريطة المراحل ---
                if self.game_state == "map":
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        mpos = pygame.math.Vector2(event.pos)
                        if mpos.distance_to(self.lvl1_center) <= 48:
                            sfx.play("MenuClick")
                            self._start_level(1)
                        elif self.unlocked_level >= 2 and mpos.distance_to(self.lvl2_center) <= 48:
                            sfx.play("MenuClick")
                            self._start_level(2)
                        elif self.unlocked_level >= 3 and mpos.distance_to(self.lvl3_center) <= 48:
                            sfx.play("MenuClick")
                            self._start_level(3)
                    continue

                # --- ج) مدخلات اللعب داخل المستوى وأزرار واجهة الفوز/الخسارة ---
                if self.level is not None:
                    self.level.handle_input(event)
                    action = getattr(self.level, "ui_action", None)
                    if action in ("home", "menu"):
                        if self.level.status == "win":
                            self._save_level_progress()
                            self.unlocked_level = max(self.unlocked_level, self.level.level_num + 1)
                        self.level = None
                        self.game_state = "menu" if action == "menu" else "map"
                        sfx.play_music("MenuMusic")
                    elif action == "next":
                        if self.level.level_num < 3:
                            self._save_level_progress()
                            next_num = self.level.level_num + 1
                            self.unlocked_level = max(self.unlocked_level, next_num)
                            self._start_level(next_num)
                        else:
                            self._reset_progress()
                            self.level = None
                            self.game_state = "map"
                            sfx.play_music("MenuMusic")
                    elif action == "retry":
                        self._start_level(self.level.level_num)

            # --- تحديث ورسم الشاشة الحالية ---
            if self.game_state == "menu":
                self.draw_menu()
            elif self.game_state == "map":
                self.draw_map()
            elif self.level is not None:
                self.level.run(dt)

            pygame.display.update()


if __name__ == "__main__":
    game = Game()
    game.run()
