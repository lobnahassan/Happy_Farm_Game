import pygame
from levels.level1 import Level
from setting import *
from support import *

class Level2(Level):
    """فئة المستوى الثاني؛ ترث من Level وتضيف محاصيل الجزر والطماطم والحوش وصندوق البريد."""

    def __init__(self, initial_money=0, initial_score=0, unlocked_crops=None, bought_props=None, house_level=1, placed_props=None):
        super().__init__(level_num=2)

        # --- 1. لوحة هدف المستوى الثاني (goal_2.png) ---
        self.goal_popup_img = self._load_clean_ui("goal_2.png", (520, 380), 220) or load_img("", "goal_2.png", (520, 380))
        self.show_goal_popup = (self.goal_popup_img is not None)

        # --- 2. استلام الرصيد والمشتريات والعناصر الموضوعة من المستوى الأول ---
        self.placed_props = list(placed_props) if placed_props else []
        self.money = initial_money
        self.score = initial_score
        if unlocked_crops:
            self.unlocked_crops = list(unlocked_crops)
        if bought_props:
            self.bought_props = list(bought_props)
        self.house_level = house_level

        for item in self.shop_items:
            if item["type"] == "crop" and item["id"] in self.unlocked_crops:
                item["bought"] = True

        # --- 3. إضافة الحوش وصندوق البريد لمتجر المستوى الثاني ---
        level2_exclusives = [
            {"id": "house",   "name": "Buy House", "price": 150, "type": "house", "bought": False, "icon": load_img("buildings", "coop_closed@128.png", (40, 38))},
            {"id": "mailbox", "name": "Mailbox",   "price": 60,  "type": "prop",  "bought": False, "icon": load_img("props", "mailbox@128.png", (36, 38))},
        ]
        self.shop_items.extend(level2_exclusives)
        self.prop_imgs["house"] = load_img("buildings", "coop_closed@256.png", (165, 155))

        # --- 4. أهداف ومؤقت المستوى الثاني (3 يقطين + 3 جزر + 3 طماطم في 250 ثانية) ---
        self.total_time = 250.0
        self.time_left = 250.0
        self.goals = {"pumpkin": 3, "carrot": 3, "tomato": 3}
        self.collected = {k: 0 for k in self.goals}

        self.goal_bars = {
            "pumpkin": self.goal_bar_img,
            "carrot":  load_img("crops", "carrot.png", (130, 44)) or self.goal_bar_img,
            "tomato":  load_img("crops", "tomato.png", (130, 44)) or self.goal_bar_img,
        }

        # --- 5. تحميل صور صواني البذور الإضافية (الجزر، الطماطم، والكاملة) ---
        self.seed_tray_carrot_img = self._load_clean_crop_tray("two_crops.png")
        self.seed_tray_all_img    = self._load_clean_crop_tray("full_crops.png")
        self.seed_tray_tomato_img = self._load_clean_crop_tray("two_tomatocrops.png")

        # --- 6. تحميل صور دراجات الجزر والطماطم ---
        self.bike_carrot_imgs = {
            1: self._load_bike_sprite("carrot_bike.png", 125),
            2: self._load_bike_sprite("2 carrot_bike.png", 125),
            3: self._load_bike_sprite("3 carrot_bike.png", 125),
        }
        self.bike_driver_carrot_imgs = {
            1: self._load_bike_sprite("carrot_man.png", 125),
            2: self._load_bike_sprite("2 carrot_man.png", 125),
            3: self._load_bike_sprite("3 carrot_man.png", 125),
        }
        self.bike_tomato_imgs = {
            1: self._load_bike_sprite("tomato_bike.png", 120),
            2: self._load_bike_sprite("2 tomatoes_bike.png", 120),
        }
        self.bike_driver_tomato_imgs = {
            1: self._load_bike_sprite("tomato_man.png", 120),
            2: self._load_bike_sprite("2 tomato_man.png", 120),
        }

    # ------------------------------------------------------------------
    # دوال مساعدة ومعالجة الاختيار اليدوي للبذور
    # ------------------------------------------------------------------
    def _load_clean_crop_tray(self, filename):
        """تنظيف خلفية صورة صينية البذور وضبط مقاسها لتطابق (250x48)."""
        img = load_img("crops", filename)
        if img is not None:
            img = img.convert_alpha()
            w, h = img.get_size()
            for x in range(w):
                for y in range(h):
                    r, g, b, a = img.get_at((x, y))
                    if a < 230 or (r > 205 and g > 205 and b > 205):
                        img.set_at((x, y), (0, 0, 0, 0))
            crop_rect = img.get_bounding_rect()
            if crop_rect.width > 0 and crop_rect.height > 0:
                img = img.subsurface(crop_rect)
            return pygame.transform.smoothscale(img, (250, 48))
        return self.seed_tray_img

    def handle_input(self, event):
        """التحكم في اختيار البذرة يدوياً من صينية البذور (يقطين، طماطم، أو جزر)."""
        if self.status == "playing" and not getattr(self, "paused", False) and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mpos = event.pos
            unlocked = getattr(self, "unlocked_crops", ["pumpkin"])
            has_carrot = "carrot" in unlocked
            has_tomato = "tomato" in unlocked

            if not getattr(self, "shop_open", False) and not getattr(self, "show_goal_popup", False) and self.seed_btn_rect.collidepoint(mpos):
                rel_x = mpos[0] - self.seed_btn_rect.x
                if rel_x < 84:
                    self.selected_crop = "pumpkin"
                    self.crop_is_selected = True
                elif rel_x < 168:
                    if has_tomato:
                        self.selected_crop = "tomato"
                        self.crop_is_selected = True
                    elif has_carrot:
                        self.selected_crop = "carrot"
                        self.crop_is_selected = True
                else:
                    if has_carrot and has_tomato:
                        self.selected_crop = "carrot"
                        self.crop_is_selected = True
                return

        super().handle_input(event)

    # ------------------------------------------------------------------
    # رسم دراجات المستوى الثاني وتحديث صينية البذور وأسهم التحديد
    # ------------------------------------------------------------------
    def _draw_vehicle(self, surf, vx):
        """رسم دراجة الجزر أو الطماطم عند تحميلها، أو العودة لدراجة المستوى الأول."""
        anchor = (vx + 62, 356)
        if len(self.vehicle_cargo) > 0 and self.vehicle_state in ("idle", "going"):
            if "carrot" in self.vehicle_cargo:
                count = min(3, self.vehicle_cargo.count("carrot"))
                img = self.bike_driver_carrot_imgs.get(count) if self.vehicle_state == "going" else self.bike_carrot_imgs.get(count)
                if img:
                    surf.blit(img, img.get_rect(midbottom=anchor))
                    return
            elif "tomato" in self.vehicle_cargo:
                count = min(2, self.vehicle_cargo.count("tomato"))
                if self.vehicle_state == "going":
                    img = self.bike_driver_tomato_imgs.get(count) or self.bike_driver_tomato_imgs.get(1)
                else:
                    img = self.bike_tomato_imgs.get(count) or self.bike_tomato_imgs.get(1)
                if img:
                    surf.blit(img, img.get_rect(midbottom=anchor))
                    return

        super()._draw_vehicle(surf, vx)

    def draw_hud(self):
        """تحديث صورة صينية البذور حسب المشتريات ورسم الأسهم الصفراء فوق البذرة المختارة."""
        unlocked = getattr(self, "unlocked_crops", ["pumpkin"])
        has_carrot = "carrot" in unlocked
        has_tomato = "tomato" in unlocked

        if has_carrot and has_tomato and getattr(self, "seed_tray_all_img", None):
            self.seed_tray_img = self.seed_tray_all_img
        elif has_tomato and not has_carrot and getattr(self, "seed_tray_tomato_img", None):
            self.seed_tray_img = self.seed_tray_tomato_img
        elif has_carrot and not has_tomato and getattr(self, "seed_tray_carrot_img", None):
            self.seed_tray_img = self.seed_tray_carrot_img

        super().draw_hud()

        # رسم الأسهم الصفراء حول الطماطم (في الوسط) أو الجزر (على اليمين)
        if getattr(self, "crop_is_selected", False) and self.selected_crop in ("tomato", "carrot"):
            surf = self.display_surface
            if has_tomato:
                cx = self.seed_btn_rect.x + (125 if self.selected_crop == "tomato" else 204)
            else:
                cx = self.seed_btn_rect.x + 125
            cy = self.seed_btn_rect.centery

            s = 2
            overlay = pygame.Surface((96 * s, 76 * s), pygame.SRCALPHA)
            ocx, ocy, rx, ry, tip, half_w = 48 * s, 38 * s, 28 * s, 18 * s, 7 * s, 5 * s
            arrows = [
                [(ocx, ocy - ry - tip), (ocx - half_w, ocy - ry), (ocx + half_w, ocy - ry)],
                [(ocx, ocy + ry + tip), (ocx - half_w, ocy + ry), (ocx + half_w, ocy + ry)],
                [(ocx - rx - tip, ocy), (ocx - rx, ocy - half_w), (ocx - rx, ocy + half_w)],
                [(ocx + rx + tip, ocy), (ocx + rx, ocy - half_w), (ocx + rx, ocy + half_w)],
            ]
            for pts in arrows:
                pygame.draw.polygon(overlay, (245, 195, 45), pts)
                pygame.draw.aalines(overlay, (175, 85, 5), True, pts)

            smooth_arrows = pygame.transform.smoothscale(overlay, (96, 76))
            surf.blit(smooth_arrows, smooth_arrows.get_rect(center=(cx, cy)))
