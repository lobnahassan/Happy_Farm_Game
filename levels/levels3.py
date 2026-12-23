import random
import pygame
from setting import *
from levels.level2 import Level2
from support import *
from audio import sfx

class FarmAnimal:
    """فئة تمثل دجاجة داخل الحظيرة (تجول، أكل، شرب، جلوس على العش، وإنتاج البيض)."""

    def __init__(self, pos, bounds_rect, anims, food_icon, water_icon, food_spot, water_spot, nest_spot, nest_full_img=None, initial_delay=14.0):
        self.pos = pygame.math.Vector2(pos)
        self.bounds = bounds_rect
        self.anims = anims
        self.food_icon = food_icon
        self.water_icon = water_icon
        self.food_spot = pygame.math.Vector2(food_spot)
        self.water_spot = pygame.math.Vector2(water_spot)
        self.nest_spot = pygame.math.Vector2(nest_spot)
        self.nest_full_img = nest_full_img

        self.direction = "down"
        self.state = "walk"
        self.state_timer = random.uniform(1.5, 3.0)
        self.anim_time = random.uniform(0.0, 4.0)
        self.target = self._pick_new_target()

        # دورة رعاية الدجاجة: تجول -> طلب طعام -> أكل -> طلب ماء -> شرب -> إنتاج البيض
        self.care_state = "roaming"
        self.care_timer = initial_delay if initial_delay is not None else random.uniform(16.0, 24.0)
        self.produce_pos = (int(self.pos.x), int(self.pos.y))
        self.produce_rect = pygame.Rect(0, 0, 26, 22)

    def _draw_care_bubble(self, surface, icon_surf):
        """رسم فقاعة الطلب البيضاء فوق الدجاجة (طعام أو ماء)."""
        bx = int(self.pos.x)
        by = int(self.pos.y - 46)
        pygame.draw.circle(surface, WHITE, (bx, by), 14)
        pygame.draw.circle(surface, WOOD_DARK, (bx, by), 14, 2)
        if icon_surf:
            surface.blit(icon_surf, icon_surf.get_rect(center=(bx, by)))

    def _pick_new_target(self, others=None):
        """اختيار نقطة تجول عشوائية متباعدة داخل حدود الحظيرة."""
        tx, ty = self.bounds.centerx, self.bounds.centery
        for _ in range(15):
            tx = random.randint(self.bounds.left + 10, self.bounds.right - 10)
            ty = random.randint(self.bounds.top + 10, self.bounds.bottom - 10)
            cand = pygame.math.Vector2(tx, ty)
            if not others or all(cand.distance_to(o.pos) > 36 for o in others if o is not self):
                return cand
        return pygame.math.Vector2(tx, ty)

    def update(self, dt, others=None):
        """تحديث حالة الدجاجة وحركتها وتفاعلها مع الطعام والماء والعش."""
        self.anim_time += dt

        if self.care_state == "roaming":
            self.care_timer -= dt
            if self.care_timer <= 0:
                self.care_state = "needs_food"

        elif self.care_state == "eating":
            diff_f = self.food_spot - self.pos
            if diff_f.length() > 5:
                self.state = "walk"
                self.pos += diff_f.normalize() * 40 * dt
                self.direction = "left" if diff_f.x < 0 else "right"
            else:
                self.direction = "left"
                self.state = "eat"
                self.care_timer -= dt
                if self.care_timer <= 0:
                    self.care_state = "roaming_water"
                    self.care_timer = random.uniform(5.0, 8.0)
                    self.state = "walk"
                    self.target = self._pick_new_target(others)

        elif self.care_state == "roaming_water":
            self.care_timer -= dt
            if self.care_timer <= 0:
                self.care_state = "needs_water"

        elif self.care_state == "drinking":
            diff_w = self.water_spot - self.pos
            if diff_w.length() > 5:
                self.state = "walk"
                self.pos += diff_w.normalize() * 40 * dt
                self.direction = "left" if diff_w.x < 0 else "right"
            else:
                self.direction = "down"
                self.state = "eat"
                self.care_timer -= dt
                if self.care_timer <= 0:
                    self.care_state = "producing"
                    self.care_timer = 2.5
                    self.state = "walk"
                    self.target = self._pick_new_target(others)

        elif self.care_state == "producing":
            diff_n = self.nest_spot - self.pos
            if diff_n.length() > 4:
                self.state = "walk"
                self.pos += diff_n.normalize() * 38 * dt
                self.direction = "right" if diff_n.x > 0 else "left"
            else:
                self.pos = pygame.math.Vector2(self.nest_spot.x, self.nest_spot.y + 4)
                self.direction = "down"
                self.state = "walk"
                self.anim_time = 0.0
                self.care_timer -= dt
                if self.care_timer <= 0:
                    self.care_state = "ready"
                    self.produce_pos = (int(self.nest_spot.x), int(self.nest_spot.y))
                    self.produce_rect.center = self.produce_pos
                    self.state = "walk"
                    self.target = self._pick_new_target(others)

        # التجول الحر داخل الحظيرة مع منع تراكب الدجاجات
        if self.care_state not in ("eating", "drinking", "producing"):
            self.state_timer -= dt
            if self.state == "walk":
                diff = self.target - self.pos
                if diff.length() > 5 and self.state_timer > 0:
                    self.pos += diff.normalize() * 30 * dt
                    if abs(diff.x) > abs(diff.y):
                        self.direction = "right" if diff.x > 0 else "left"
                    else:
                        self.direction = "down" if diff.y > 0 else "up"
                else:
                    self.state = "eat"
                    self.state_timer = random.uniform(1.8, 3.0)
            else:
                if self.state_timer <= 0:
                    self.state = "walk"
                    self.state_timer = random.uniform(2.5, 4.2)
                    self.target = self._pick_new_target(others)

            if others:
                for o in others:
                    if o is not self and o.care_state not in ("eating", "drinking"):
                        sep = self.pos - o.pos

                        dist = sep.length()
                        if 0 < dist < 34:
                            self.pos += sep.normalize() * (34 - dist) * 0.5
                self.pos.x = max(self.bounds.left + 8, min(self.bounds.right - 8, self.pos.x))
                self.pos.y = max(self.bounds.top + 8, min(self.bounds.bottom - 8, self.pos.y))

    def draw(self, surface):
        """رسم ظل الدجاجة وجسمها وفقاعة الطلب أو عش البيض الجاهز."""
        shadow = self.anims.get("shadow")
        if shadow:
            surface.blit(shadow, shadow.get_rect(center=(int(self.pos.x), int(self.pos.y) + 2)))

        key = f"{self.state}_{self.direction}"
        frames = self.anims.get(key) or self.anims.get("walk_down")
        if frames:
            speed = 5.5 if self.state == "walk" else 3.5
            img = frames[int(self.anim_time * speed) % len(frames)]
            surface.blit(img, img.get_rect(midbottom=(int(self.pos.x), int(self.pos.y))))

        if self.care_state == "needs_food":
            self._draw_care_bubble(surface, self.food_icon)
        elif self.care_state == "needs_water":
            self._draw_care_bubble(surface, self.water_icon)
        elif self.care_state == "ready" and self.nest_full_img:
            surface.blit(self.nest_full_img, self.nest_full_img.get_rect(center=self.produce_pos))


class Level3(Level2):
    """فئة المستوى الثالث؛ تجمع زراعة المحاصيل مع تربية الدجاج وبيع البيض."""

    def __init__(self, initial_money=0, initial_score=0, unlocked_crops=None, bought_props=None, house_level=1, placed_props=None):
        super().__init__(initial_money, initial_score, unlocked_crops, bought_props, house_level, placed_props)
        self.level_num = 3
        self.placed_props = list(placed_props) if placed_props else []

        # --- 1. لوحة هدف المستوى الثالث (goal_3.png) ---
        self.goal_popup_img = self._load_clean_ui("goal_3.png", (520, 380), 220) or load_img("", "goal_3.png", (520, 380))
        self.show_goal_popup = (self.goal_popup_img is not None)

        # --- 2. أهداف ومؤقت المستوى الثالث (بيع 9 بيضات في 320 ثانية) ---
        self.total_time = 320.0
        self.time_left = 320.0
        self.goals = {"egg": 9}
        self.collected = {"egg": 0}
        self.goal_bars = {
            "egg": self._load_clean_ui("egg.png", (130, 44), 220) or load_img("props", "egg.png", (130, 44)),
        }

        # --- 3. أيقونات الطعام والماء وسلة البيض ---
        self.food_bubble_icon = self._load_clean_ui("seed_chikeen.png", (20, 20), 220) or load_img("props", "seed_chikeen.png", (20, 20))
        self.water_bubble_icon = (
            load_img("props", "bucket_full.png.png", (20, 20))
            or load_img("bucket_full.png", (20, 20))
        )
        self.basin_has_water = False
        self.trough_has_food = False

        self.egg_basket_img = load_img("props", "egg_basket.png", (36, 36))
        self.egg_icon = (
            self.egg_basket_img
            or load_img("icons", "egg@64.png", (26, 26))
            or load_img("icons", "egg.png", (26, 26))
            or self._make_produce_icon()
        )
        self.icons["egg"] = self.egg_icon

        # --- 4. صور دراجة البيض ---
        self.egg_bike_img = self._load_bike_sprite("egg_bike.png", 125)
        self.egg_man_img = self._load_bike_sprite("egg_man.png", 125)

        # --- 5. رسوميات حظيرة الدجاج، المعلف، وأحواض الماء ---
        self.chicken_coop_img = load_img("buildings", "coop_open@128.png", (98, 84))
        self.chicken_food_bag = self._load_clean_ui("seed_chikeen.png", (28, 32), 220) or load_img("icons", "seed_chikeen.png", (28, 32))
        self.chicken_trough_empty = self._load_clean_ui("bucket_chicken.png", (52, 38), 240) or load_img("props", "bucket_chicken.png", (52, 38))
        self.chicken_trough_full = self._load_clean_ui("seeds_bucket.png", (60, 55), 240) or load_img("props", "seeds_bucket.png", (52, 38))
        self.water_basin_empty = self._load_clean_basin("bucket.png", (34, 28))
        self.water_basin_full = self._load_clean_basin("water_bucket.png", (34, 28))

        self.chicken_trough_rect = pygame.Rect(74, 345, 54, 40)
        self.chicken_water_rect = pygame.Rect(185, 355, 34, 28)

        # --- 6. تهيئة الدجاجات والأعشاش وحدود الحركة ---
        self.chicken_anims = self._load_animal_anims("chicken", (38, 38), (28, 12))
        self.lower_chicken_bounds = pygame.Rect(140, 318, 132, 72)
        self.empty_nest_img = load_img("props", "empty_nest.png", (38, 30))
        self.egg_nest_img = load_img("props", "egg_nest.png", (38, 30))

        self.animals = [
            FarmAnimal((155, 332), self.lower_chicken_bounds, self.chicken_anims, self.food_bubble_icon, self.water_bubble_icon, (136, 355), (176, 356), (252, 324), self.egg_nest_img, initial_delay=16.0),
            FarmAnimal((250, 382), self.lower_chicken_bounds, self.chicken_anims, self.food_bubble_icon, self.water_bubble_icon, (136, 380), (176, 382), (252, 386), self.egg_nest_img, initial_delay=25.0),
        ]

        # --- 7. إضافة عناصر الدجاج إلى المتجر ---
        chicken_shop_icon = (
            pygame.transform.smoothscale(self.chicken_anims["walk_down"][0], (36, 36))
            if self.chicken_anims.get("walk_down")
            else self.egg_icon
        )
        self.shop_items.extend([
            {"id": "chicken",      "name": "Buy Chicken",  "price": 120, "type": "animal", "bought": False, "icon": chicken_shop_icon},
            {"id": "chicken_feed", "name": "Chicken Feed", "price": 25,  "type": "animal", "bought": False, "icon": self.chicken_food_bag},
            {"id": "chicken_nest", "name": "Chicken Nest", "price": 40,  "type": "animal", "bought": False, "icon": self.empty_nest_img},
            {"id": "water_basin",  "name": "Water Basin",  "price": 35,  "type": "animal", "bought": False, "icon": self.water_basin_empty},
        ])

        # --- 8. جدران الحظيرة المستطيلة وبوابتها كعوائق حركة ---
        self.gate_obstacle = pygame.Rect(284, 330, 22, 66)
        self.player.obstacles.extend([
            pygame.Rect(45, 275, 258, 22),
            pygame.Rect(45, 396, 258, 22),
            pygame.Rect(42, 280, 22, 134),
            pygame.Rect(284, 280, 22, 50),
            self.gate_obstacle,
        ])

        # --- 9. لوحة النصر النهائي وزينة السياج ---
        self.win_panel_img = load_img("", "level_win.png", (520, 380)) or self.win_panel_img
        self.flower_planter_img = self._load_clean_ui("flower_planter@128.png", (46, 36), 220) or load_img("props", "flower_planter@128.png", (46, 36))
        self.berry_bush_img = self._load_clean_ui("berry_bush@128.png", (38, 32), 220) or load_img("nature", "berry_bush@128.png", (38, 32))

    # ------------------------------------------------------------------
    # دوال تجهيز رسوميات الحيوانات والأحواض
    # ------------------------------------------------------------------
    def _load_clean_basin(self, filename, size):
        """تجهيز صورة حوض ماء الدجاج وقصه بشكل بيضاوي ناعم."""
        raw = load_img("props", filename)
        if raw is None:
            return None
        w, h = raw.get_size()
        crop = raw.subsurface(pygame.Rect(int(w * 0.14), int(h * 0.16), int(w * 0.72), int(h * 0.68))).copy()
        scaled = pygame.transform.smoothscale(crop, size).convert_alpha()
        mask = pygame.Surface(size, pygame.SRCALPHA)
        pygame.draw.ellipse(mask, (255, 255, 255, 255), (0, 0, size[0], size[1]))
        scaled.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        return scaled

    def _make_produce_icon(self):
        """إنشاء أيقونة بيضة احتياطية في حال عدم توفر الصورة."""
        surf = pygame.Surface((28, 28), pygame.SRCALPHA)
        pygame.draw.ellipse(surf, (255, 250, 235), (7, 4, 14, 20))
        pygame.draw.ellipse(surf, (165, 125, 75), (7, 4, 14, 20), 2)
        return surf

    def _load_animal_anims(self, animal_name, size, shadow_size):
        """تقطيع لوحات المشي والأكل للدجاج (4 صفوف × 4 أعمدة) وتنظيف الخلفية."""
        def clean_outer_white(surf, threshold=235):
            surf = surf.convert_alpha()
            w, h = surf.get_size()
            visited = set()
            stack = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
            while stack:
                x, y = stack.pop()
                if (x, y) in visited or not (0 <= x < w and 0 <= y < h):
                    continue
                visited.add((x, y))
                r, g, b, a = surf.get_at((x, y))
                if a < 230 or (r > threshold and g > threshold and b > threshold):
                    surf.set_at((x, y), (0, 0, 0, 0))
                    stack.extend([(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)])
            return surf

        def load_grid_4x4(filename):
            for folder in ("animals", "props", "player", "nature"):
                raw = load_img(folder, filename)
                if raw is not None:
                    raw = raw.convert_alpha()
                    sw, sh = raw.get_size()
                    cw, rh = sw // 4, sh // 4
                    dirs = ["up", "left", "down", "right"]
                    res = {}
                    for r, d in enumerate(dirs):
                        frames = []
                        for c in range(4):
                            cell = raw.subsurface(pygame.Rect(c * cw, r * rh, cw, rh)).copy()
                            frames.append(pygame.transform.smoothscale(clean_outer_white(cell, 235), size))
                        res[d] = frames
                    return res
            return {}

        walk_map = load_grid_4x4(f"{animal_name}_walk.png")
        eat_map = load_grid_4x4(f"{animal_name}_eat.png")

        shadow_surf = None
        for folder in ("animals", "props", "player", "nature"):
            s_raw = load_img(folder, f"{animal_name}_shadow.png")
            if s_raw is not None:
                shadow_surf = pygame.transform.smoothscale(clean_outer_white(s_raw, 220), shadow_size)
                break

        anims = {"shadow": shadow_surf}
        for d in ("up", "left", "down", "right"):
            anims[f"walk_{d}"] = walk_map.get(d, [])
            anims[f"eat_{d}"] = eat_map.get(d, walk_map.get(d, []))
        return anims

    # ------------------------------------------------------------------
    # شراء وإضافة الدجاج والعلف والأعشاش وأحواض الماء
    # ------------------------------------------------------------------
    def spawn_bought_animal(self, item_id, pos=None):
        """إضافة العنصر أو الحيوان المشترى من المتجر وتفعيله داخل الحظيرة."""
        if not hasattr(self, "nests"):
            self.nests = []
        if not hasattr(self, "water_basins"):
            self.water_basins = []

        if item_id == "chicken":
            spawn_pos = pos if pos is not None else (225, 358)
            nest_pos = self.nests[-1] if self.nests else (252, 355)
            new_animal = FarmAnimal(
                spawn_pos,
                self.lower_chicken_bounds,
                self.chicken_anims,
                self.food_bubble_icon,
                self.water_bubble_icon,
                (136, 368),
                (176, 368),
                nest_pos,
                self.egg_nest_img,
                initial_delay=12.0,
            )
            self.animals.append(new_animal)

        elif item_id == "chicken_feed":
            self.trough_has_food = True
            self.trough_timer = 5.0
            for a in self.animals:
                if a.care_state in ("roaming", "needs_food"):
                    a.care_state = "eating"
                    a.care_timer = 3.2

        elif item_id == "chicken_nest" and pos is not None:
            self.nests.append(pos)
            for a in self.animals:
                a.nest_spot = pygame.math.Vector2(pos)

        elif item_id == "water_basin" and pos is not None:
            self.water_basins.append({
                "rect": pygame.Rect(int(pos[0] - 17), int(pos[1] - 14), 34, 28),
                "has_water": False,
            })

    # ------------------------------------------------------------------
    # معالجة المدخلات والمهام الخاصة بالحظيرة والدجاج
    # ------------------------------------------------------------------
    def _is_in_pen(self, pos):
        """التحقق مما إذا كانت النقطة داخل حدود حظيرة الدجاج المستطيلة."""
        return (55 <= pos[0] <= 295) and (288 <= pos[1] <= 402)

    def handle_input(self, event):
        """توجيه الفلاحة للدخول والخروج من بوابة الحظيرة والعناية بالدجاج وجمع البيض."""
        if getattr(self, "shop_open", False) or getattr(self, "pending_placement", None) is not None:
            super().handle_input(event)
            return

        if self.status == "playing" and not getattr(self, "paused", False) and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mpos = event.pos
            player_in = self._is_in_pen(self.player.pos)

            # 1. النقر على حوض ماء الدجاج الأساسي
            if self.chicken_water_rect.inflate(16, 16).collidepoint(mpos):
                dest = pygame.math.Vector2(self.chicken_water_rect.centerx - 24, self.chicken_water_rect.centery + 4)
                if not player_in:
                    self.player.target_pos = pygame.math.Vector2(322, 385)
                    self.pending_task = ("walk_through_gate_in", (dest, ("fill_water_basin", None)))
                else:
                    self.player.target_pos = dest
                    self.pending_task = ("fill_water_basin", None)
                return

            # 2. النقر على أي حوض ماء إضافي تم شراؤه
            for idx_b, b in enumerate(getattr(self, "water_basins", [])):
                if b["rect"].inflate(16, 16).collidepoint(mpos):
                    dest = pygame.math.Vector2(b["rect"].centerx - 24, b["rect"].centery + 4)
                    if not player_in:
                        self.player.target_pos = pygame.math.Vector2(322, 385)
                        self.pending_task = ("walk_through_gate_in", (dest, ("fill_extra_basin", idx_b)))
                    else:
                        self.player.target_pos = dest
                        self.pending_task = ("fill_extra_basin", idx_b)
                    return

            # 3. النقر على معلف البذور
            if self.chicken_trough_rect.inflate(14, 14).collidepoint(mpos):
                dest = pygame.math.Vector2(132, 385)
                if not player_in:
                    self.player.target_pos = pygame.math.Vector2(305, 385)
                    self.pending_task = ("walk_through_gate_in", (dest, ("fill_chicken_trough", None)))
                else:
                    self.player.target_pos = dest
                    self.pending_task = ("fill_chicken_trough", None)
                return

            # 4. النقر على الدجاجة أو عش البيض الجاهز
            for animal in self.animals:
                hit_area = pygame.Rect(int(animal.pos.x - 32), int(animal.pos.y - 68), 64, 80)
                if (animal.care_state == "ready" and animal.produce_rect.inflate(18, 18).collidepoint(mpos)) or hit_area.collidepoint(mpos):
                    if animal.care_state in ("needs_food", "needs_water", "ready"):
                        dest = pygame.math.Vector2(215, 385)
                        if not player_in:
                            self.player.target_pos = pygame.math.Vector2(305, 385)
                            self.pending_task = ("walk_through_gate_in", (dest, ("care_animal", animal)))
                        else:
                            self.player.target_pos = dest
                            self.pending_task = ("care_animal", animal)
                        return

            # 5. الدخول أو الخروج من بوابة الحظيرة عند النقر داخلها أو خارجها
            if self._is_in_pen(mpos) and not player_in:
                self.player.target_pos = pygame.math.Vector2(305, 385)
                self.pending_task = ("walk_through_gate_in", (pygame.math.Vector2(mpos), None))
                return

            if player_in and not self._is_in_pen(mpos):
                self.player.target_pos = pygame.math.Vector2(325, 385)
                self.pending_task = ("finish_exit_click", event)
                return

        super().handle_input(event)

    def process_pending_task(self):
        """تنفيذ مهام العناية بالدجاج (عبور البوابة، تعبئة الماء، وضع العلف، وجمع البيض)."""
        if self.pending_task and self.work_timer <= 0:
            t_type, t_data = self.pending_task

            if t_type == "walk_through_gate_in" and (self.player.target_pos - self.player.pos).length() <= 28:
                inside_dest, next_action = t_data
                self.player.target_pos = inside_dest
                self.pending_task = next_action
                return

            if t_type == "fill_water_basin" and (self.player.target_pos - self.player.pos).length() <= 35:
                self.pending_task = None
                if self.has_water or self.player.has_water:
                    sfx.play("GardenWater")
                    self.has_water = False
                    self.player.has_water = False
                    self.basin_has_water = True
                    self.player.direction_name = "right"
                    self.player.play_action("water", 0.9)
                    self.work_timer = 0.9
                    for a in self.animals:
                        if a.care_state in ("roaming_water", "needs_water"):
                            a.care_state = "drinking"
                            a.care_timer = 3.2
                elif self.bucket_state == "empty":
                    sfx.play("well")
                    self.bucket_state = "filling"
                    self.bucket_fill_timer = 3.5
                return

            if t_type == "fill_extra_basin" and (self.player.target_pos - self.player.pos).length() <= 35:
                self.pending_task = None
                basins = getattr(self, "water_basins", [])
                if 0 <= t_data < len(basins) and (self.has_water or self.player.has_water):
                    sfx.play("GardenWater")
                    self.has_water = False
                    self.player.has_water = False
                    basins[t_data]["has_water"] = True
                    self.player.direction_name = "right"
                    self.player.play_action("water", 0.9)
                    self.work_timer = 0.9
                    for a in self.animals:
                        if a.care_state in ("roaming_water", "needs_water"):
                            a.water_spot = pygame.math.Vector2(basins[t_data]["rect"].left - 10, basins[t_data]["rect"].centery)
                            a.care_state = "drinking"
                            a.care_timer = 3.2
                elif self.bucket_state == "empty":
                    sfx.play("well")
                    self.bucket_state = "filling"
                    self.bucket_fill_timer = 3.5
                return

            if t_type == "fill_chicken_trough" and (self.player.target_pos - self.player.pos).length() <= 35:
                self.pending_task = None
                sfx.play("ChickenIdleOne")
                self.trough_has_food = True
                self.player.play_action("harvest", 0.45)
                self.work_timer = 0.45
                for a in self.animals:
                    if a.care_state in ("roaming", "needs_food"):
                        a.care_state = "eating"
                        a.care_timer = 3.0
                return

            if t_type == "finish_exit_click" and (self.player.target_pos - self.player.pos).length() <= 28:
                self.pending_task = None
                super().handle_input(t_data)
                return

            if t_type == "care_animal" and (self.player.target_pos - self.player.pos).length() <= 35:
                self.pending_task = None
                animal = t_data
                if animal.care_state == "needs_food":
                    sfx.play("ChickenIdleOne")
                    self.trough_has_food = True
                    animal.care_state = "eating"
                    animal.care_timer = 2.8
                    self.player.play_action("harvest", 0.45)
                    self.work_timer = 0.45
                elif animal.care_state == "needs_water":
                    if self.player.has_water:
                        sfx.play("GardenWater")
                        self.player.has_water = False
                        self.basin_has_water = True
                        animal.care_state = "drinking"
                        animal.care_timer = 3.2
                        self.player.play_action("water", 0.55)
                        self.work_timer = 0.55
                    elif self.bucket_state == "empty":
                        sfx.play("well")
                        self.bucket_state = "filling"
                        self.bucket_fill_timer = 3.5
                elif animal.care_state == "ready":
                    sfx.play("HenEgg")
                    animal.care_state = "roaming"
                    animal.care_timer = random.uniform(4.0, 7.0)
                    self.basket = ["egg"]
                    self.player.carried_crop = "egg"
                    self.player.has_crop = True
                    self.player.play_action("harvest", 0.35)
                    self.work_timer = 0.35
                return

        super().process_pending_task()

    # ------------------------------------------------------------------
    # تحديث البيع ورسم الحظيرة والدجاج
    # ------------------------------------------------------------------
    def update_systems(self, dt):
        """احتساب 3 بيضات عن كل سلة بيض مباعة في السوق."""
        was_going = (self.vehicle_state == "going")
        egg_baskets_sold = self.vehicle_cargo.count("egg")

        super().update_systems(dt)

        if was_going and self.vehicle_state != "going" and egg_baskets_sold > 0:
            self.collected["egg"] += egg_baskets_sold * 2
            sfx.play("MoneyPickup")

    def _draw_vehicle(self, surf, vx):
        """رسم دراجة سلة البيض عند تحميلها، أو العودة لدراجات المحاصيل."""
        anchor = (vx + 62, 356)
        if len(self.vehicle_cargo) > 0 and self.vehicle_state in ("idle", "going") and "egg" in self.vehicle_cargo:
            img = self.egg_man_img if self.vehicle_state == "going" else self.egg_bike_img
            if img:
                surf.blit(img, img.get_rect(midbottom=anchor))
                return
        super()._draw_vehicle(surf, vx)

    def _draw_pen_back(self, surf):
        """رسم الجزء الخلفي من سياج الحظيرة والقن والمعلف وأحواض الماء والأعشاش."""
        wood_light = (214, 156, 86)
        wood_dark = (118, 68, 28)
        rx, ry, rw, rh = 55, 285, 240, 124

        for offset in (0, 10):
            y_top = ry + offset
            pygame.draw.line(surf, wood_dark, (rx + 8, y_top), (rx + rw - 8, y_top), 7)
            pygame.draw.line(surf, wood_light, (rx + 8, y_top), (rx + rw - 8, y_top), 3)
            pygame.draw.line(surf, wood_dark, (rx + 6, y_top), (rx + 6, y_top + rh - 10), 7)
            pygame.draw.line(surf, wood_light, (rx + 6, y_top), (rx + 6, y_top + rh - 10), 3)

        for px, py in [(rx + 8, ry), (rx + rw // 2, ry), (rx + rw - 8, ry), (rx + 6, ry + rh // 2)]:
            pygame.draw.rect(surf, wood_light, (px - 5, py - 10, 10, 24), border_radius=3)
            pygame.draw.rect(surf, wood_dark, (px - 5, py - 10, 10, 24), 2, border_radius=3)

        if self.chicken_coop_img:
            surf.blit(self.chicken_coop_img, (68, 262))

        trough_img = self.chicken_trough_full if self.trough_has_food else self.chicken_trough_empty
        if trough_img:
            surf.blit(trough_img, (74, 345))

        chk_basin = self.water_basin_full if self.basin_has_water else self.water_basin_empty
        if chk_basin:
            surf.blit(chk_basin, (185, 355))

        if getattr(self, "empty_nest_img", None):
            for a in self.animals:
                surf.blit(self.empty_nest_img, self.empty_nest_img.get_rect(center=(int(a.nest_spot.x), int(a.nest_spot.y))))
            for nx, ny in getattr(self, "nests", []):
                surf.blit(self.empty_nest_img, self.empty_nest_img.get_rect(center=(int(nx), int(ny))))

        for b in getattr(self, "water_basins", []):
            b_img = self.water_basin_full if b["has_water"] else self.water_basin_empty
            if b_img:
                surf.blit(b_img, b["rect"].topleft)

    def _draw_pen_front(self, surf):
        """رسم الجزء الأمامي من سياج الحظيرة والبوابة المتحركة والزهور."""
        wood_light = (214, 156, 86)
        wood_dark = (118, 68, 28)
        rx, ry, rw, rh = 55, 285, 240, 124

        gate_open = getattr(self, "gate_is_open", False)
        gate_x = rx + rw - 6
        gate_top_y = ry + 44
        gate_bot_y = ry + 86

        for offset in (0, 10):
            y_bot = ry + rh - 10 + offset
            pygame.draw.line(surf, wood_dark, (rx + 8, y_bot), (gate_x, y_bot), 7)
            pygame.draw.line(surf, wood_light, (rx + 8, y_bot), (gate_x, y_bot), 3)
            pygame.draw.line(surf, wood_dark, (gate_x, ry + offset), (gate_x, gate_top_y + offset // 2), 7)
            pygame.draw.line(surf, wood_light, (gate_x, ry + offset), (gate_x, gate_top_y + offset // 2), 3)
            pygame.draw.line(surf, wood_dark, (gate_x, gate_bot_y + offset // 2), (gate_x, y_bot), 7)
            pygame.draw.line(surf, wood_light, (gate_x, gate_bot_y + offset // 2), (gate_x, y_bot), 3)

        for py in (gate_top_y - 4, gate_bot_y - 4):
            pygame.draw.rect(surf, wood_light, (gate_x - 5, py, 10, 16), border_radius=3)
            pygame.draw.rect(surf, wood_dark, (gate_x - 5, py, 10, 16), 2, border_radius=3)

        if gate_open:
            for dy in (6, 16):
                pygame.draw.rect(surf, wood_light, (gate_x, gate_top_y + dy, 32, 6), border_radius=2)
                pygame.draw.rect(surf, wood_dark, (gate_x, gate_top_y + dy, 32, 6), 2, border_radius=2)
        else:
            for dx in (-2, 3):
                pygame.draw.rect(surf, wood_light, (gate_x + dx, gate_top_y + 6, 5, 34), border_radius=2)
                pygame.draw.rect(surf, wood_dark, (gate_x + dx, gate_top_y + 6, 5, 34), 2, border_radius=2)

        for px, py in [(rx + 8, ry + rh - 10), (rx + rw // 2, ry + rh - 10), (gate_x, ry + rh - 10)]:
            pygame.draw.rect(surf, wood_light, (px - 5, py - 10, 10, 24), border_radius=3)
            pygame.draw.rect(surf, wood_dark, (px - 5, py - 10, 10, 24), 2, border_radius=3)

        if self.berry_bush_img:
            surf.blit(self.berry_bush_img, (rx - 6, ry + rh - 26))
            surf.blit(self.berry_bush_img, (rx + rw - 32, ry + rh - 26))
        if self.flower_planter_img:
            surf.blit(self.flower_planter_img, (rx + rw // 2 - 23, ry + rh - 6))

    def draw_environment(self):
        """رسم بيئة المستوى الثالث شاملةً حظيرة الدجاج وجميع الدجاجات."""
        super().draw_environment()
        self._draw_pen_back(self.display_surface)
        self._draw_pen_front(self.display_surface)
        for animal in self.animals:
            animal.draw(self.display_surface)

    def run(self, dt):
        """تحديث حالة بوابة الحظيرة، حركة الدجاج، ومنطق المستوى الثالث في كل إطار."""
        dt = min(dt, 0.05)
        at_doorway = (265 <= self.player.pos.x <= 335) and (335 <= self.player.pos.y <= 405)
        crossing_gate = (
            self.pending_task is not None
            and self.pending_task[0] in ("walk_through_gate_in", "finish_exit_click")
        )
        self.gate_is_open = at_doorway or crossing_gate

        if self.gate_is_open:
            if self.gate_obstacle in self.player.obstacles:
                self.player.obstacles.remove(self.gate_obstacle)
        else:
            if self.gate_obstacle not in self.player.obstacles:
                self.player.obstacles.append(self.gate_obstacle)

        was_eating = any(a.care_state == "eating" for a in self.animals)
        was_drinking = any(a.care_state == "drinking" for a in self.animals)

        if self.status == "playing" and not getattr(self, "paused", False):
            for animal in self.animals:
                if self.basin_has_water and animal.care_state == "needs_water":
                    animal.care_state = "drinking"
                    animal.care_timer = 3.2
                if self.trough_has_food and animal.care_state == "needs_food":
                    animal.care_state = "eating"
                    animal.care_timer = 3.0
                animal.update(dt, self.animals)

        now_eating = any(a.care_state == "eating" for a in self.animals)
        now_drinking = any(a.care_state == "drinking" for a in self.animals)

        if getattr(self, "trough_timer", 0) > 0:
            self.trough_timer -= dt
            if self.trough_timer <= 0:
                self.trough_has_food = False
        elif was_eating and not now_eating:
            self.trough_has_food = False

        if was_drinking and not now_drinking:
            self.basin_has_water = False

        super().run(dt)
