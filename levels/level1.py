import os
import math
import pygame
from setting import *
from player import Player
from support import *
from audio import sfx

class Level:
    """الفئة الأساسية للمستوى الأول؛ تدير الزراعة، السقي، الجد، الدراجة، المتجر، وواجهة المستخدم."""

    def __init__(self, level_num=1):
        self.display_surface = pygame.display.get_surface()
        self.all_sprites = pygame.sprite.Group()
        self.level_num = level_num

        # --- 1. إعدادات المتجر والأيقونات والعناصر القابلة للشراء ---
        self.shop_open = False
        self.shop_btn_rect = pygame.Rect(SCREEN_WIDTH - 140, 16, 125, 42)
        self.unlocked_crops = ["pumpkin"]
        self.house_level = 1
        self.bought_props = []

        self.icons = {
            "pumpkin": load_img("icons", "pumpkin@64.png", (34, 34)),
            "carrot":  load_img("icons", "carrot@64.png", (34, 34)),
            "tomato":  load_img("icons", "tomato@64.png", (34, 34)),
        }

        self.prop_imgs = {
            "coop":           load_img("buildings", "coop_closed@128.png", (145, 115)),
            "beehive":        load_img("props", "beehive@256.png", (70, 80)),
            "scarecrow":      load_img("props", "scarecrow@256.png", (75, 95)),
            "flower_planter": load_img("props", "flower_planter@128.png", (52, 42)),
            "mailbox":        load_img("props", "mailbox@128.png", (44, 58)),
            "wheelbarrow":    load_img("props", "wheelbarrow@128.png", (62, 50)),
            "berry_bush":     load_img("nature", "berry_bush@128.png", (54, 46)),
            "tree_round":     load_img("nature", "tree_round@256.png", (95, 115)),
        }

        self.shop_items = [
            {"id": "carrot",         "name": "Carrot Seeds", "price": 50, "type": "crop", "bought": False, "icon": self.icons.get("carrot")},
            {"id": "tomato",         "name": "Tomato Seeds", "price": 80, "type": "crop", "bought": False, "icon": self.icons.get("tomato")},
            {"id": "flower_planter", "name": "Flower Box",   "price": 45, "type": "prop", "bought": False, "icon": load_img("props", "flower_planter@128.png", (38, 34))},
            {"id": "wheelbarrow",    "name": "Wheelbarrow",  "price": 75, "type": "prop", "bought": False, "icon": load_img("props", "wheelbarrow@128.png", (38, 34))},
            {"id": "berry_bush",     "name": "Berry Bush",   "price": 55, "type": "prop", "bought": False, "icon": load_img("nature", "berry_bush@128.png", (38, 34))},
            {"id": "tree_round",     "name": "Green Tree",   "price": 95, "type": "prop", "bought": False, "icon": load_img("nature", "tree_round@256.png", (36, 40))},
        ]

        self.selected_placed_idx = None
        self.delete_placed_rect = None

        # --- 2. الأرضية، شخصية الفلاحة، الجد، والبئر ---
        self.background = create_farm_background(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.player = Player((486, 375), self.all_sprites)
        self.grandpa_anims = self._load_grandpa_sheet(88) or {}

        self.well_img = load_img("props", "well.png", (126, 152))
        self.well_rect = pygame.Rect(680, 108, 126, 152)
        self.grandpa_rect = pygame.Rect(565, 135, 65, 85)
        self.bucket_rect = pygame.Rect(655, 212, 42, 42)
        self.bucket_full_img = (
            self._load_clean_ui("bucket_full.png.png", (42, 42), 220)
            or self._load_clean_ui("bucket_full.png", (42, 42), 220)
        )

        # --- 3. لوحة هدف المرحلة في البداية ---
        self.goal_popup_img = self._load_clean_ui(f"goal_{self.level_num}.png", (520, 380), 220) or load_img("", f"goal_{self.level_num}.png", (520, 380))
        self.show_goal_popup = (self.goal_popup_img is not None)
        self.goal_ok_rect = pygame.Rect(SCREEN_WIDTH // 2 - 75, SCREEN_HEIGHT // 2 + 65, 150, 52)

        # --- 4. صور الدراجة وعناصر شريط الحالة (HUD) ---
        self.bike_img = self._load_bike_sprite("bike.png", 122)
        self.bike_pumpkin_img = self._load_bike_sprite("pumpkin_bike.png", 122)
        self.bike_pumpkin_2_img = self._load_bike_sprite("2 pumpkin_bike.png", 122)
        self.bike_money_img = self._load_bike_sprite("bike_money.png", 122)
        self.bike_driver_img = self._load_bike_sprite("bike_driver.png", 122)
        self.bike_driver_pumpkin_img = self._load_bike_sprite("pumpkin_man.png", 122)
        self.bike_driver_pumpkin_2_img = self._load_bike_sprite("2 pumpkin_man.png", 122)

        self.money_bar_img = self._load_clean_ui("money.jpg", (210, 44), 220)
        self.seed_tray_img = self._load_clean_ui("seed_tray.png", (250, 48), 220)
        self.goal_bar_img = self._load_clean_ui("pumpkin.jpg", (130, 44), 220)
        self.goal_bars = {"pumpkin": self.goal_bar_img}
        self.clock_img = load_img("icons", "clock.png", (86, 86))

        self.seed_btn_rect = pygame.Rect(SCREEN_WIDTH - 265, SCREEN_HEIGHT - 58, 250, 48)
        self.crop_is_selected = False

        # --- 5. لوحتا الفوز والخسارة وأزرارهما ---
        self.win_panel_img = load_img("", "level_complete.png", (520, 380))
        self.lose_panel_img = load_img("", "level_failed.png", (520, 380))
        px, py = SCREEN_WIDTH // 2 - 260, SCREEN_HEIGHT // 2 - 190
        self.popup_rect = pygame.Rect(px, py, 520, 380)
        self.home_btn_rect = pygame.Rect(px + 65, py + 222, 175, 58)
        self.action_btn_rect = pygame.Rect(px + 280, py + 222, 175, 58)
        self.ui_action = None

        # --- 6. إعدادات الدراجة، البئر، وأحواض الزراعة الستة ---
        self.vehicle_home_x = 765.0
        self.vehicle_x = 765.0
        self.vehicle_y = 270
        self.vehicle_state = "idle"
        self.vehicle_cargo = []
        self.vehicle_has_money = False
        self.pending_vehicle_money = 0
        self.throw_anim = None

        self.bike_rect = pygame.Rect(int(self.vehicle_x), self.vehicle_y, 125, 86)
        self.send_btn_rect = pygame.Rect(int(self.vehicle_home_x + 135), self.vehicle_y + 24, 38, 38)

        self.bucket_state = "empty"
        self.bucket_fill_timer = 0.0
        self.grandpa_pos = pygame.math.Vector2(596, 198)

        self.plots = [
            Plot(640, 475), Plot(740, 455),
            Plot(680, 520), Plot(780, 500),
            Plot(720, 565), Plot(820, 545),
        ]

        # --- 7. الإيقاف المؤقت (Pause)، المؤقت، والأهداف ---
        self.paused = False
        self.pause_btn_rect = pygame.Rect(SCREEN_WIDTH - 205, 16, 52, 42)
        self.resume_btn_rect = pygame.Rect(SCREEN_WIDTH // 2 - 110, SCREEN_HEIGHT // 2 - 20, 220, 52)
        self.pause_home_rect = pygame.Rect(SCREEN_WIDTH // 2 - 110, SCREEN_HEIGHT // 2 + 48, 220, 52)

        self.total_time = 120.0
        self.time_left = self.total_time
        self.alarm_played = False
        self.goals = {"pumpkin": 4}
        self.collected = {"pumpkin": 0}
        self.selected_crop = "pumpkin"
        self.money = 0
        self.has_water = False
        self.basket = []
        self.pending_task = None
        self.work_timer = 0.0
        self.digging_plot = None
        self.status = "playing"
        self.anim_time = 0.0

        self.font = pygame.font.SysFont("Arial", 19, bold=True)
        self.big_font = pygame.font.SysFont("Arial", 32, bold=True)

        # عوائق الحركة الأساسية في أرض المزرعة
        self.player.obstacles = [
            pygame.Rect(555, 145, 85, 70),
            pygame.Rect(680, 120, 116, 130),
            pygame.Rect(230, 50, 290, 175),
            pygame.Rect(self.bike_rect.left - 5, self.bike_rect.top + 15, self.bike_rect.width + 10, self.bike_rect.height - 15),
        ]

        self.placed_props = []
        self.pending_placement = None

    # ------------------------------------------------------------------
    # دوال تحميل وتجهيز صور الواجهة والدراجة والجد
    # ------------------------------------------------------------------
    def _load_clean_ui(self, filename, size, threshold=205):
        """تحميل عنصر واجهة وإزالة الخلفية الفاتحة والحواف البيضاء حوله."""
        img = None
        for folder in ("soil", "props", "crops", "icons"):
            img = load_img(folder, filename)
            if img is not None:
                break
        if img is not None:
            img = img.convert_alpha()
            w, h = img.get_size()
            visited = set()
            stack = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
            while stack:
                x, y = stack.pop()
                if (x, y) in visited or not (0 <= x < w and 0 <= y < h):
                    continue
                visited.add((x, y))
                r, g, b, a = img.get_at((x, y))
                if a < 230 or (r > threshold and g > threshold and b > threshold):
                    img.set_at((x, y), (0, 0, 0, 0))
                    stack.extend([(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)])

            for _ in range(3):
                edge_pixels = []
                for y in range(1, h - 1):
                    for x in range(1, w - 1):
                        r, g, b, a = img.get_at((x, y))
                        if a > 0:
                            empty_neighbors = sum(
                                1 for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
                                if img.get_at((nx, ny))[3] == 0
                            )
                            if (empty_neighbors >= 1 and r > 140 and g > 140 and b > 140) or empty_neighbors >= 3:
                                edge_pixels.append((x, y))
                for x, y in edge_pixels:
                    img.set_at((x, y), (0, 0, 0, 0))

            crop_rect = img.get_bounding_rect()
            if crop_rect.width > 0 and crop_rect.height > 0:
                img = img.subsurface(crop_rect)
            if size:
                img = pygame.transform.smoothscale(img, size)
        return img

    def _load_bike_sprite(self, filename, target_w=124):
        """تحميل صورة الدراجة بعرض موحد مع الحفاظ على نسبة الارتفاع الطبيعية."""
        img = None
        for folder in ("props", "crops"):
            img = load_img(folder, filename)
            if img is not None:
                break
        if img is not None:
            img = img.convert_alpha()
            w, h = img.get_size()
            visited = set()
            stack = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
            while stack:
                x, y = stack.pop()
                if (x, y) in visited or not (0 <= x < w and 0 <= y < h):
                    continue
                visited.add((x, y))
                r, g, b, a = img.get_at((x, y))
                if a < 245 or (r > 215 and g > 215 and b > 215):
                    img.set_at((x, y), (0, 0, 0, 0))
                    stack.extend([(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)])
            crop_rect = img.get_bounding_rect()
            if crop_rect.width > 0 and crop_rect.height > 0:
                img = img.subsurface(crop_rect)
            aspect = img.get_height() / max(1, img.get_width())
            return pygame.transform.smoothscale(img, (target_w, max(1, int(target_w * aspect))))
        return None

    def _load_grandpa_sheet(self, target_h=88):
        """تقطيع لوحات الرسوم المتحركة للجد (المشي، تدوير البئر، والجلوس)."""
        def load_sheet(base_name):
            path = os.path.join("graphics", "grandpa", base_name + ".png")
            return pygame.image.load(path).convert_alpha() if os.path.exists(path) else None

        def slice_grid(sheet, row_idx, total_rows, total_cols, used_cols, h_target):
            if sheet is None:
                return []
            sw, sh = sheet.get_size()
            cw, rh = sw // total_cols, sh // total_rows
            frames = []
            for c in used_cols:
                cell = sheet.subsurface(pygame.Rect(c * cw, row_idx * rh, cw, rh)).copy()
                aspect = cw / max(1, rh)
                frames.append(pygame.transform.smoothscale(cell, (max(1, int(h_target * aspect)), h_target)))
            return frames

        walk_sheet = load_sheet("grandpa_walk")
        pump_sheet = load_sheet("well_grandpa (2)")
        sit_sheet = load_sheet("grandpa_sit")
        idle_sheet = load_sheet("grandpa_idle_sheet")

        anims = {}
        if walk_sheet:
            anims["walk_right_frames"] = slice_grid(walk_sheet, 6, 8, 6, range(6), int(target_h * 1.12))
            anims["walk_left_frames"] = slice_grid(walk_sheet, 7, 8, 6, range(6), int(target_h * 1.12))

        if pump_sheet:
            sw, sh = pump_sheet.get_size()
            cw, rh = sw // 4, sh // 2
            pump_frames = []
            for r in range(2):
                for c in range(4):
                    cell = pump_sheet.subsurface(pygame.Rect(c * cw, r * rh, cw, rh)).copy()
                    aspect = cw / max(1, rh)
                    pump_frames.append(pygame.transform.smoothscale(cell, (max(1, int(target_h * 1.08 * aspect)), int(target_h * 1.08))))
            anims["pump_frames"] = pump_frames

        if sit_sheet:
            s_frames = slice_grid(sit_sheet, 2, 3, 8, [4, 5, 6, 7], int(target_h * 1.02))
            if s_frames:
                anims["sit_frames"] = s_frames
                anims["idle"] = s_frames[0]

        if idle_sheet:
            i_frames = slice_grid(idle_sheet, 0, 5, 5, [0, 1, 2, 3, 4], int(target_h * 1.10))
            if i_frames:
                anims["idle_frames"] = i_frames
                if "idle" not in anims:
                    anims["idle"] = i_frames[0]

        return anims

    def set_plot_crop(self, plot, crop_name):
        """تعيين صور مراحل النمو داخل الحوض حسب نوع البذرة المختارة."""
        plot.crop_type = crop_name
        plot.seeds_img = load_uniform_stage(f"{crop_name}_seed@128.png", 88, 0)
        plot.custom_sprout = load_uniform_stage(f"{crop_name}_sprout@128.png", 88, 0)
        plot.young_img = load_uniform_stage(f"{crop_name}_young@128.png", 88, 0)
        plot.ripe_img = load_uniform_stage(f"{crop_name}_ripe@128.png", 88, 0)

    # ------------------------------------------------------------------
    # معالجة نقرات الماوس وتنفيذ المهام
    # ------------------------------------------------------------------
    def handle_input(self, event):
        """معالجة جميع نقرات الفأرة داخل المستوى (الهدف، المتجر، البئر، الدراجة، والأحواض)."""
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        mpos = event.pos

        # 0. إغلاق لوحة هدف المستوى عند الضغط على OK
        if getattr(self, "show_goal_popup", False):
            if getattr(self, "goal_ok_rect", None) and self.goal_ok_rect.collidepoint(mpos):
                sfx.play("MenuClick")
                self.show_goal_popup = False
            return

        # 1. أزرار لوحتي الفوز والخسارة
        if self.status in ("win", "lose"):
            if self.home_btn_rect.collidepoint(mpos):
                sfx.play("MenuClick")
                self.ui_action = "home"
            elif self.action_btn_rect.collidepoint(mpos):
                sfx.play("MenuClick")
                self.ui_action = "next" if self.status == "win" else "retry"
            return

        # 2. قائمة الإيقاف المؤقت
        if self.pause_btn_rect.collidepoint(mpos):
            sfx.play("MenuClick")
            self.paused = not self.paused
            return

        if self.paused:
            if self.resume_btn_rect.collidepoint(mpos):
                sfx.play("MenuClick")
                self.paused = False
            elif self.pause_home_rect.collidepoint(mpos):
                sfx.play("MenuClick")
                self.ui_action = "menu"
            return

        # 3. تثبيت العنصر أو الحيوان في المكان المنقور بعد الشراء
        if self.pending_placement is not None:
            p_type, p_id = self.pending_placement
            if p_type == "animal" and hasattr(self, "spawn_bought_animal"):
                self.spawn_bought_animal(p_id, mpos)
            else:
                self.placed_props.append((p_id, mpos))
                self.player.obstacles.append(pygame.Rect(mpos[0] - 28, mpos[1] - 20, 56, 40))
            sfx.play("ItemPut")
            self.pending_placement = None
            return

        # 4. فتح المتجر والشراء منه
        if self.shop_btn_rect.collidepoint(mpos):
            sfx.play("ShopPage")
            self.shop_open = not self.shop_open
            return

        if self.shop_open:
            px, py = SCREEN_WIDTH // 2 - 220, 45
            for i, item in enumerate(self.shop_items):
                ry = py + 48 + i * 42
                buy_rect = pygame.Rect(px + 325, ry + 2, 95, 32)
                if buy_rect.collidepoint(mpos) and not item["bought"] and self.money >= item["price"]:
                    sfx.play("MarketBuy")
                    self.money -= item["price"]
                    if item["type"] == "crop":
                        item["bought"] = True
                        self.unlocked_crops.append(item["id"])
                    elif item["type"] == "house":
                        self.house_level = 2
                        self.bought_props.append("house")
                        self.pending_placement = ("prop", "house")
                        self.shop_open = False
                    elif item["type"] == "animal":
                        if item["id"] == "chicken_feed":
                            if hasattr(self, "spawn_bought_animal"):
                                self.spawn_bought_animal("chicken_feed")
                            self.shop_open = False
                        else:
                            self.pending_placement = ("animal", item["id"])
                            self.shop_open = False
                    elif item["type"] == "prop":
                        self.bought_props.append(item["id"])
                        self.pending_placement = ("prop", item["id"])
                        self.shop_open = False
            return

        # 5. تحديد أو حذف العناصر الموضوعة على المزرعة
        if getattr(self, "delete_placed_rect", None) and self.delete_placed_rect.collidepoint(mpos):
            if getattr(self, "selected_placed_idx", None) is not None and 0 <= self.selected_placed_idx < len(self.placed_props):
                _, del_pos = self.placed_props.pop(self.selected_placed_idx)
                obs_box = pygame.Rect(del_pos[0] - 30, del_pos[1] - 25, 60, 45)
                self.player.obstacles = [ob for ob in self.player.obstacles if not ob.colliderect(obs_box)]
                sfx.play("MenuClick")
            self.selected_placed_idx = None
            self.delete_placed_rect = None
            return

        for idx in range(len(self.placed_props) - 1, -1, -1):
            pid, pos = self.placed_props[idx]
            img = self.prop_imgs.get(pid)
            if img and img.get_rect(center=pos).collidepoint(mpos):
                self.selected_placed_idx = None if getattr(self, "selected_placed_idx", None) == idx else idx
                return
        self.selected_placed_idx = None

        # 6. التفاعل مع صينية البذور، البئر، الدراجة، وأحواض الزراعة
        if self.seed_btn_rect.collidepoint(mpos):
            self.selected_crop = "pumpkin"
            self.crop_is_selected = True
            return

        if self.bucket_rect.collidepoint(mpos) or self.well_rect.collidepoint(mpos) or self.grandpa_rect.collidepoint(mpos):
            if self.bucket_state == "empty":
                sfx.play("well")
                self.bucket_state = "filling"
                self.bucket_fill_timer = 3.5
            elif self.bucket_state == "full":
                self.player.target_pos = pygame.math.Vector2(self.bucket_rect.left - 18, self.bucket_rect.centery + 10)
                self.pending_task = ("take_bucket", None)
            return

        if self.send_btn_rect.collidepoint(mpos) and self.vehicle_state == "idle":
            if len(self.basket) > 0:
                self.player.target_pos = pygame.math.Vector2(self.bike_rect.centerx - 10, self.bike_rect.bottom + 18)
                self.pending_task = ("vehicle", None)
            elif len(self.vehicle_cargo) > 0:
                sfx.play("BicycleLeaving")
                self.vehicle_state = "going"
            return

        if self.bike_rect.collidepoint(mpos):
            if self.vehicle_has_money and self.vehicle_state == "idle":
                sfx.play("MoneyPickup")
                self.money += getattr(self, "pending_vehicle_money", 0)
                self.pending_vehicle_money = 0
                self.vehicle_has_money = False
            elif len(self.basket) > 0 and self.vehicle_state == "idle":
                self.player.target_pos = pygame.math.Vector2(self.bike_rect.centerx - 10, self.bike_rect.bottom + 18)
                self.pending_task = ("load_bike", None)
            return

        for plot in self.plots:
            if plot.rect.collidepoint(mpos):
                self.player.target_pos = pygame.math.Vector2(plot.center[0] - 44, plot.center[1] + 4)
                self.pending_task = ("plot", plot)
                return

        if self.has_water or self.player.has_water:
            self.has_water = False
            self.player.has_water = False

        self.player.target_pos = pygame.math.Vector2(mpos)
        self.pending_task = None

    def process_pending_task(self):
        """تنفيذ المهمة المعلقة فور وصول الفلاحة إلى الهدف المحدد."""
        if not self.pending_task or self.work_timer > 0:
            return
        if (self.player.target_pos - self.player.pos).length() <= 58:
            task_type, obj = self.pending_task
            self.pending_task = None

            if task_type == "take_bucket" and self.bucket_state == "full":
                sfx.play("ItemPut")
                self.has_water = True
                self.bucket_state = "empty"

            elif task_type == "vehicle" and (len(self.basket) > 0 or len(self.vehicle_cargo) > 0) and self.vehicle_state == "idle":
                if len(self.basket) > 0:
                    self.vehicle_cargo.extend(self.basket)
                    self.basket.clear()
                    self.player.has_crop = False
                sfx.play("BicycleLeaving")
                self.vehicle_state = "going"

            elif task_type == "plot":
                self.player.pos = pygame.math.Vector2(self.player.target_pos)
                self.player.rect.midbottom = (int(self.player.pos.x), int(self.player.pos.y))
                dx = obj.rect.centerx - self.player.pos.x
                dy = obj.rect.centery - self.player.pos.y
                self.player.direction_name = ("right" if dx > 0 else "left") if abs(dx) > abs(dy) else ("down" if dy > 0 else "up")

                if obj.state == "empty":
                    sfx.play("Plant")
                    self.set_plot_crop(obj, self.selected_crop or "pumpkin")
                    obj.state = "digging"
                    obj.timer = 0.0
                    self.player.play_action("hoe", 1.8)
                    self.work_timer = 1.8
                    self.digging_plot = obj
                elif obj.state in ("planted", "needs_water") and self.has_water:
                    sfx.play("GardenWater")
                    obj.state = "watered"
                    obj.timer = 0.0
                    self.has_water = False
                    self.player.direction_name = "right"
                    self.player.play_action("water", 1.2)
                    self.work_timer = 1.2
                elif obj.state == "needs_rake":
                    sfx.play("Plant")
                    obj.state = "growing"
                    obj.timer = 0.0
                    self.player.play_action("rake", 1.8)
                    self.work_timer = 1.8
                elif obj.state == "ready":
                    sfx.play("Sickle")
                    crop_name = getattr(obj, "crop_type", "pumpkin")
                    obj.state = "empty"
                    obj.timer = 0.0
                    self.basket = [crop_name]
                    self.player.carried_crop = crop_name
                    self.player.has_crop = True
                    self.player.play_action("harvest", 0.4)
                    self.work_timer = 0.4
                    self.player.target_pos = pygame.math.Vector2(self.player.pos)

            elif task_type == "load_bike":
                if len(self.basket) > 0 and self.vehicle_state == "idle" and (pygame.math.Vector2(self.bike_rect.center) - self.player.pos).length() <= 140:
                    sfx.play("ItemPut")
                    item = self.basket.pop(0)
                    self.player.has_crop = len(self.basket) > 0
                    self.throw_anim = {
                        "item": item,
                        "start": pygame.math.Vector2(self.player.rect.centerx, self.player.rect.top + 22),
                        "end": pygame.math.Vector2(self.bike_rect.left + 36, self.bike_rect.top + 26),
                        "t": 0.0,
                        "duration": 0.40,
                    }

    # ------------------------------------------------------------------
    # تحديث الأنظمة والرسم
    # ------------------------------------------------------------------
    def update_systems(self, dt):
        """تحديث حركة الجد عند البئر، رمي المحصول في الدراجة، ورحلات البيع إلى السوق."""
        self.player.has_water = self.has_water
        self.player.has_crop = len(self.basket) > 0
        self.player.carried_crop = self.basket[0] if len(self.basket) > 0 else "pumpkin"
        self.anim_time += dt

        if self.work_timer > 0:
            self.work_timer -= dt
            if self.work_timer <= 0 and self.digging_plot is not None:
                self.digging_plot.state = "planted"
                self.digging_plot.timer = 0.0
                self.digging_plot = None

        # حركة الجد بين الحجر والبئر لتعبئة الدلو
        sit_spot = pygame.math.Vector2(596, 198)
        pump_spot = pygame.math.Vector2(774, 248)
        if self.bucket_state == "filling":
            diff = pump_spot - self.grandpa_pos
            if diff.length() > 4:
                self.grandpa_pos += diff.normalize() * 95 * dt
            else:
                self.grandpa_pos = pygame.math.Vector2(pump_spot)
                self.bucket_fill_timer -= dt
                if self.bucket_fill_timer <= 0:
                    self.bucket_state = "full"
        else:
            diff = sit_spot - self.grandpa_pos
            if diff.length() > 4:
                self.grandpa_pos += diff.normalize() * 95 * dt
            else:
                self.grandpa_pos = pygame.math.Vector2(sit_spot)

        # حركة قوس المحصول المرمي نحو صندوق الدراجة
        if self.throw_anim is not None:
            self.throw_anim["t"] += dt
            if self.throw_anim["t"] >= self.throw_anim["duration"]:
                self.vehicle_cargo.append(self.throw_anim["item"])
                self.vehicle_has_money = False
                self.throw_anim = None

        # حركة الدراجة ذهاباً وإياباً من السوق وحساب الأرباح المعلقة
        if self.vehicle_state == "going":
            self.vehicle_x += 240 * dt
            if self.vehicle_x > SCREEN_WIDTH + 60:
                if len(self.vehicle_cargo) > 0:
                    bonus = (5 if "beehive" in self.bought_props else 0) + (10 if self.house_level >= 2 else 0)
                    for crop in self.vehicle_cargo:
                        if crop in self.collected:
                            self.collected[crop] += 1
                        self.pending_vehicle_money = getattr(self, "pending_vehicle_money", 0) + 50 + bonus
                    self.vehicle_cargo.clear()
                    self.vehicle_has_money = True
                self.vehicle_state = "returning"
        elif self.vehicle_state == "returning":
            self.vehicle_x -= 240 * dt
            if self.vehicle_x <= self.vehicle_home_x:
                self.vehicle_x = self.vehicle_home_x
                self.vehicle_state = "idle"


    def draw_environment(self):
        """رسم البئر، العناصر المشتراة، الجد، دلو الماء، والدراجة."""
        surf = self.display_surface

        if self.well_img:
            surf.blit(self.well_img, (680, 118))

        # رسم العناصر الموضوعة على المزرعة مع زر الحذف X عند تحديدها
        self.delete_placed_rect = None
        for idx, (pid, pos) in enumerate(self.placed_props):
            img = self.prop_imgs.get(pid)
            if img:
                rect = img.get_rect(center=pos)
                surf.blit(img, rect)

                if getattr(self, "selected_placed_idx", None) == idx:
                    pygame.draw.rect(surf, (255, 220, 80), rect.inflate(6, 6), 2, border_radius=6)
                    del_center = (rect.centerx, rect.bottom + 12)
                    self.delete_placed_rect = pygame.Rect(del_center[0] - 11, del_center[1] - 11, 22, 22)
                    pygame.draw.circle(surf, (215, 55, 55), del_center, 11)
                    pygame.draw.circle(surf, (255, 255, 255), del_center, 11, 2)
                    pygame.draw.line(surf, (255, 255, 255), (del_center[0] - 4, del_center[1] - 4), (del_center[0] + 4, del_center[1] + 4), 2)
                    pygame.draw.line(surf, (255, 255, 255), (del_center[0] + 4, del_center[1] - 4), (del_center[0] - 4, del_center[1] + 4), 2)

        # رسم الجد في حالته الحالية (جلوس، مشي، أو تدوير البئر)
        sit_spot = pygame.math.Vector2(596, 198)
        pump_spot = pygame.math.Vector2(774, 248)
        foot_pos = (int(self.grandpa_pos.x), int(self.grandpa_pos.y))
        g_img = None

        if self.bucket_state == "filling":
            if (pump_spot - self.grandpa_pos).length() > 5:
                wf = self.grandpa_anims.get("walk_right_frames")
                g_img = wf[int(self.anim_time * 6.5) % len(wf)] if wf else None
            else:
                pf = self.grandpa_anims.get("pump_frames")
                g_img = pf[int(self.anim_time * 3.8) % len(pf)] if pf else None
        else:
            if (sit_spot - self.grandpa_pos).length() > 5:
                wf = self.grandpa_anims.get("walk_left_frames")
                g_img = wf[int(self.anim_time * 6.5) % len(wf)] if wf else None
            else:
                sf = self.grandpa_anims.get("sit_frames")
                sit_cycle = [0, 0, 0, 1, 2, 3, 2, 1, 0, 0]
                g_img = sf[sit_cycle[int(self.anim_time * 1.2) % len(sit_cycle)]] if sf else self.grandpa_anims.get("idle")

        if g_img:
            surf.blit(g_img, g_img.get_rect(midbottom=foot_pos))

        if self.bucket_state == "full" and self.bucket_full_img:
            surf.blit(self.bucket_full_img, self.bucket_rect.topleft)

        vx = int(self.vehicle_x)
        self._draw_vehicle(surf, vx)

        if self.vehicle_state == "idle":
            cx, cy = self.send_btn_rect.center
            arrow_pts = [(cx - 8, cy - 4), (cx + 1, cy - 4), (cx + 1, cy - 8), (cx + 10, cy), (cx + 1, cy + 8), (cx + 1, cy + 4), (cx - 8, cy + 4)]
            pygame.draw.polygon(surf, (230, 40, 40), arrow_pts)
            pygame.draw.polygon(surf, (150, 15, 15), arrow_pts, 1)

    def _draw_vehicle(self, surf, vx):
        """رسم الدراجة حسب حمولتها وحالتها (فارغة، محملة باليقطين، ذاهبة، عائدة، أو بالنقود)."""
        count = len(self.vehicle_cargo)
        anchor = (vx + 62, 356)

        if self.vehicle_state == "going":
            img = (self.bike_driver_pumpkin_2_img if count >= 2 else self.bike_driver_pumpkin_img) or self.bike_driver_img
        elif self.vehicle_state == "returning" and self.bike_driver_img:
            img = pygame.transform.flip(self.bike_driver_img, True, False)
        elif count >= 2 and self.bike_pumpkin_2_img:
            img = self.bike_pumpkin_2_img
        elif count == 1 and self.bike_pumpkin_img:
            img = self.bike_pumpkin_img
        elif self.vehicle_has_money and self.bike_money_img:
            img = self.bike_money_img
        else:
            img = self.bike_img

        if img:
            surf.blit(img, img.get_rect(midbottom=anchor))

    def draw_hud(self):
        """رسم واجهة المستخدم العلوية والسفلية والنوافذ المنبثقة (المتجر، الإيقاف، الهدف، الفوز/الخسارة)."""
        surf = self.display_surface

        # 1. المنبه وعقرب الوقت
        clock_x, clock_y = 16, 12
        if self.clock_img:
            surf.blit(self.clock_img, (clock_x, clock_y))

        cx, cy = clock_x + 43, clock_y + 50
        progress = 1 - (self.time_left / self.total_time)
        angle = -math.pi / 2 + progress * 2 * math.pi
        pygame.draw.line(surf, (215, 35, 35), (cx, cy), (cx + 22 * math.cos(angle), cy + 22 * math.sin(angle)), 3)
        pygame.draw.circle(surf, (95, 65, 40), (cx, cy), 4)
        pygame.draw.circle(surf, (215, 180, 110), (cx, cy), 2)

        # 2. شريط النقود والمستوى وأشرطة الأهداف السفلية
        row_y = SCREEN_HEIGHT - 56
        mbar_x = 15
        if self.money_bar_img:
            surf.blit(self.money_bar_img, (mbar_x, row_y))
        m_txt = self.font.render(f"{self.money}    LVL {self.level_num}/3", True, WOOD_DARK)
        surf.blit(m_txt, (mbar_x + 48, row_y + 11))

        gx = 240
        for crop_name, req in self.goals.items():
            bar_img = self.goal_bars.get(crop_name) or self.goal_bar_img
            if bar_img:
                surf.blit(bar_img, (gx, row_y))
            g_txt = self.font.render(f"{self.collected[crop_name]}/{req}", True, WOOD_DARK)
            surf.blit(g_txt, (gx + 54, row_y + 11))
            gx += 136

        # 3. صينية البذور والأسهم الصفراء حول اليقطين
        tray_w, tray_h = 250, 48
        tray_x = SCREEN_WIDTH - tray_w - 15
        tray_y = row_y - 2
        self.seed_btn_rect.topleft = (tray_x, tray_y)
        self.seed_btn_rect.size = (tray_w, tray_h)
        if self.seed_tray_img:
            surf.blit(self.seed_tray_img, (tray_x, tray_y))

        if self.crop_is_selected and self.selected_crop == "pumpkin":
            cx, cy = tray_x + 46, tray_y + 24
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

        # 4. زرا الإيقاف المؤقت والمتجر
        pygame.draw.rect(surf, WOOD_BAR, self.pause_btn_rect, border_radius=12)
        pygame.draw.rect(surf, WOOD_DARK, self.pause_btn_rect, 3, border_radius=12)
        px_c, py_c = self.pause_btn_rect.center
        pygame.draw.rect(surf, WOOD_DARK, (px_c - 8, py_c - 9, 5, 18), border_radius=2)
        pygame.draw.rect(surf, WOOD_DARK, (px_c + 3, py_c - 9, 5, 18), border_radius=2)

        pygame.draw.rect(surf, WOOD_BAR, self.shop_btn_rect, border_radius=12)
        pygame.draw.rect(surf, WOOD_DARK, self.shop_btn_rect, 3, border_radius=12)
        s_txt = self.font.render("SHOP" if not self.shop_open else "CLOSE", True, WOOD_DARK)
        surf.blit(s_txt, s_txt.get_rect(center=self.shop_btn_rect.center))

        # 5. معاينة العنصر الجاري تثبيته على المزرعة
        if self.pending_placement is not None:
            mx, my = pygame.mouse.get_pos()
            hint = self.font.render("Click on the farm to place it!", True, WHITE)
            pygame.draw.rect(surf, (65, 40, 15, 220), (SCREEN_WIDTH // 2 - 165, 18, 330, 34), border_radius=12)
            surf.blit(hint, hint.get_rect(center=(SCREEN_WIDTH // 2, 35)))

            _, pid = self.pending_placement
            preview = self.prop_imgs.get(pid) or self.icons.get(pid)
            if preview:
                ghost = preview.copy()
                ghost.set_alpha(180)
                surf.blit(ghost, ghost.get_rect(center=(mx, my)))

        # 6. نافذة المتجر
        if self.shop_open:
            panel_w = 440
            panel_h = 72 + len(self.shop_items) * 42
            px, py = SCREEN_WIDTH // 2 - panel_w // 2, 45
            panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
            pygame.draw.rect(panel, (248, 224, 180, 248), (0, 0, panel_w, panel_h), border_radius=18)
            pygame.draw.rect(panel, WOOD_DARK, (0, 0, panel_w, panel_h), 4, border_radius=18)
            surf.blit(panel, (px, py))

            title = self.big_font.render("FARM SHOP", True, WOOD_DARK)
            surf.blit(title, title.get_rect(center=(px + panel_w // 2, py + 24)))

            for i, item in enumerate(self.shop_items):
                ry = py + 48 + i * 42
                pygame.draw.rect(surf, (235, 205, 155), (px + 16, ry, panel_w - 32, 36), border_radius=10)
                if item.get("icon"):
                    surf.blit(item["icon"], item["icon"].get_rect(center=(px + 42, ry + 18)))
                name_s = self.font.render(item["name"], True, WOOD_DARK)
                surf.blit(name_s, (px + 72, ry + 7))

                buy_rect = pygame.Rect(px + 325, ry + 2, 95, 32)
                if item["bought"]:
                    btn_col, label = (120, 175, 95), "OWNED"
                elif self.money >= item["price"]:
                    btn_col, label = (240, 185, 45), f"${item['price']}"
                else:
                    btn_col, label = (180, 170, 160), f"${item['price']}"

                pygame.draw.rect(surf, btn_col, buy_rect, border_radius=8)
                pygame.draw.rect(surf, WOOD_DARK, buy_rect, 2, border_radius=8)
                b_txt = self.font.render(label, True, WOOD_DARK)
                surf.blit(b_txt, b_txt.get_rect(center=buy_rect.center))

        # 7. نافذة الإيقاف المؤقت
        if self.paused and self.status == "playing":
            dim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            dim.fill((0, 0, 0, 120))
            surf.blit(dim, (0, 0))

            box = pygame.Rect(SCREEN_WIDTH // 2 - 170, SCREEN_HEIGHT // 2 - 110, 340, 235)
            pygame.draw.rect(surf, (248, 224, 180), box, border_radius=20)
            pygame.draw.rect(surf, WOOD_DARK, box, 4, border_radius=20)

            p_title = self.big_font.render("GAME PAUSED", True, WOOD_DARK)
            surf.blit(p_title, p_title.get_rect(center=(SCREEN_WIDTH // 2, box.y + 42)))

            pygame.draw.rect(surf, (115, 185, 65), self.resume_btn_rect, border_radius=14)
            pygame.draw.rect(surf, WOOD_DARK, self.resume_btn_rect, 3, border_radius=14)
            r_txt = self.font.render("RESUME", True, WHITE)
            surf.blit(r_txt, r_txt.get_rect(center=self.resume_btn_rect.center))

            pygame.draw.rect(surf, (225, 155, 55), self.pause_home_rect, border_radius=14)
            pygame.draw.rect(surf, WOOD_DARK, self.pause_home_rect, 3, border_radius=14)
            h_txt = self.font.render("HOME", True, WHITE)
            surf.blit(h_txt, h_txt.get_rect(center=self.pause_home_rect.center))

        # 8. لوحة هدف المستوى في البداية
        if getattr(self, "show_goal_popup", False) and getattr(self, "goal_popup_img", None):
            dim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            dim.fill((0, 0, 0, 120))
            surf.blit(dim, (0, 0))
            rect = self.goal_popup_img.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
            surf.blit(self.goal_popup_img, rect)
            self.goal_ok_rect = pygame.Rect(rect.centerx - 75, rect.centery + 55, 150, 52)

        # 9. لوحتا الفوز والخسارة
        if self.status in ("win", "lose"):
            dim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            dim.fill((0, 0, 0, 110))
            surf.blit(dim, (0, 0))

            panel = self.win_panel_img if self.status == "win" else self.lose_panel_img
            if panel:
                surf.blit(panel, self.popup_rect.topleft)
                if self.status == "win":
                    earn_txt = self.big_font.render(f"Earned: ${self.money}", True, (110, 60, 20))
                    surf.blit(earn_txt, earn_txt.get_rect(center=(SCREEN_WIDTH // 2, self.popup_rect.y + 205)))

    def run(self, dt):
        """تحديث ورسم جميع عناصر المستوى في كل إطار."""
        if getattr(self, "show_goal_popup", False):
            self.display_surface.blit(self.background, (0, 0))
            self.draw_environment()
            for plot in self.plots:
                plot.draw(self.display_surface)
            self.all_sprites.draw(self.display_surface)
            self.draw_hud()
            return

        if self.status == "playing" and not self.paused:
            self.time_left -= dt
            if self.time_left <= 15.0 and not getattr(self, "alarm_played", False):
                sfx.play("15secondsAlarm")
                self.alarm_played = True
            self.update_systems(dt)
            if self.vehicle_state == "idle" and not self.vehicle_has_money and all(self.collected[k] >= self.goals[k] for k in self.goals):
                sfx.play("GameWin")
                self.status = "win"
            elif self.time_left <= 0:
                sfx.play("GameOver")
                self.time_left = 0
                self.status = "lose"


        self.display_surface.blit(self.background, (0, 0))
        self.draw_environment()

        if not self.paused:
            for plot in self.plots:
                plot.update(dt)
            self.all_sprites.update(dt)
            self.process_pending_task()

        for plot in self.plots:
            plot.draw(self.display_surface)

        self.all_sprites.draw(self.display_surface)

        if self.throw_anim is not None:
            ta = self.throw_anim
            p = min(1.0, ta["t"] / ta["duration"])
            pos = ta["start"].lerp(ta["end"], p)
            pos.y -= 55 * (4 * p * (1 - p))
            icon = self.icons.get(ta["item"])
            if icon:
                rot_icon = pygame.transform.rotate(icon, -p * 360)
                self.display_surface.blit(rot_icon, rot_icon.get_rect(center=(int(pos.x), int(pos.y))))

        self.draw_hud()
