import os
import pygame


class Player(pygame.sprite.Sprite):
    """فئة شخصية الفلاحة المسؤولة عن الحركة، الرسوم المتحركة، وحمل المحاصيل والأدوات."""

    def __init__(self, pos, group):
        super().__init__(group)

        # --- 1. تحميل لوحة المشي والوقوف الأساسية (8 صفوف × 6 أعمدة) ---
        self.sheet_anims = self._load_walk_sheet("farmer_sheet", scale=0.72)
        self.char_size = self.sheet_anims["idle_down"][0].get_size()

        # --- 2. تحميل لوحة الحفر بالفأس والتمشيط (4 صفوف × 5 أعمدة) ---
        self.hoe_anims = self._load_hoe_sheet("hoe_sheet", rows=4, cols=5)

        # --- 3. تحميل لوحة حمل الدلو وسكب الماء (6 صفوف × 6 أعمدة) ---
        self.water_walk_anims, self.water_pour_anims = self._load_water_sheet("water_sheet", rows=6, cols=6)

        # --- 4. تحميل لوحات قطف وحمل المحاصيل والبيض (5 صفوف × 6 أعمدة) ---
        self.carry_anims = self._load_carry_sheet("pumpkin_carry", rows=5, cols=6)
        self.carrot_carry_anims = self._load_carry_sheet("farmer_carrot", rows=5, cols=6)
        self.tomato_carry_anims = self._load_carry_sheet("farmer_tomato", rows=5, cols=6)
        self.egg_carry_anims = self._load_carry_sheet("farmer_egg", rows=5, cols=6)

        # --- 5. خصائص الموقع والحركة والحالة ---
        self.direction_name = "down"
        self.image = self.sheet_anims["idle_down"][0]
        self.pos = pygame.math.Vector2(pos)
        self.target_pos = pygame.math.Vector2(pos)
        self.rect = self.image.get_rect(midbottom=(int(self.pos.x), int(self.pos.y)))
        self.speed = 128

        self.action = None
        self.action_timer = 0.0
        self.action_duration = 0.85
        self.has_water = False
        self.has_crop = False
        self.carried_crop = "pumpkin"
        self.walk_time = 0.0
        self.obstacles = []

    # ------------------------------------------------------------------
    # دوال مساعدة لتحميل وتنظيف لوحات الرسوميات (Sprite Sheets)
    # ------------------------------------------------------------------
    def _find_path(self, base_name):
        """البحث عن مسار ملف الصورة في مجلدات الشخصية المتاحة."""
        for folder in ("graphics/player", "graphics/farmer"):
            for ext in (".png", ".jpg", ".jpeg"):
                path = os.path.join(folder, base_name + ext)
                if os.path.exists(path):
                    return path
        return None

    def _get_target_height(self):
        """حساب الارتفاع المرجعي للشخصية لتوحيد المقاس بين جميع الحركات."""
        ref_rect = self.sheet_anims["idle_down"][0].get_bounding_rect()
        return ref_rect.height if ref_rect.height > 10 else int(self.char_size[1] * 0.78)

    def _clean_bg(self, img):
        """إزالة الخلفية البيضاء مع الحفاظ على بياض العينين."""
        w, h = img.get_size()
        for x in range(w):
            for y in range(h):
                r, g, b, a = img.get_at((x, y))
                if a == 0:
                    continue
                in_eyes_zone = (int(w * 0.34) <= x <= int(w * 0.66)) and (int(h * 0.25) <= y <= int(h * 0.45))
                if not in_eyes_zone and (r > 215 and g > 215 and b > 215):
                    img.set_at((x, y), (0, 0, 0, 0))
        return img

    # ------------------------------------------------------------------
    # تقطيع لوحات الرسوم المتحركة (المشي، الحفر، السقي، الحمل)
    # ------------------------------------------------------------------
    def _load_walk_sheet(self, base_name, scale=0.72):
        """تقطيع لوحة المشي والوقوف في الاتجاهات الأربعة (8 صفوف × 6 أعمدة)."""
        path = self._find_path(base_name)
        sheet = self._clean_bg(pygame.image.load(path).convert_alpha())
        sw, sh = sheet.get_size()
        rows, cols = 8, 6
        cw, rh = sw // cols, sh // rows

        row_names = [
            "idle_down", "idle_up", "idle_right", "idle_left",
            "walk_down", "walk_up", "walk_right", "walk_left",
        ]
        canvas_w, canvas_h = int(cw * scale), int(rh * scale)

        result = {}
        for r, key in enumerate(row_names):
            frames = []
            for c in range(cols):
                sub = sheet.subsurface(pygame.Rect(c * cw, r * rh, cw, rh)).copy()
                crop = sub.get_bounding_rect()
                if crop.width > 8 and crop.height > 8:
                    sub = sub.subsurface(crop)
                    scaled = pygame.transform.smoothscale(sub, (max(1, int(sub.get_width() * scale)), max(1, int(sub.get_height() * scale))))
                    canvas = pygame.Surface((canvas_w, canvas_h), pygame.SRCALPHA)
                    canvas.blit(scaled, scaled.get_rect(midbottom=(canvas_w // 2, canvas_h - 4)))
                    frames.append(canvas)
            result[key] = frames if frames else [pygame.Surface((canvas_w, canvas_h), pygame.SRCALPHA)]
        return result

    def _load_hoe_sheet(self, base_name, rows=4, cols=5):
        """تقطيع لوحة الحفر بالمعول والتمشيط عبر الكشف التلقائي عن حدود كل إطار."""
        path = self._find_path(base_name)
        if not path:
            return {}
        sheet = pygame.image.load(path).convert_alpha()
        sw, sh = sheet.get_size()
        row_h = sh // rows
        target_h = self._get_target_height()

        dirs = ["hoe_down", "hoe_up", "hoe_right", "hoe_left"]
        result = {}
        for r, key in enumerate(dirs):
            row_surf = sheet.subsurface(pygame.Rect(0, r * row_h, sw, row_h))
            active_cols = [any(row_surf.get_at((x, y))[3] > 40 for y in range(row_h)) for x in range(sw)]

            # دمج الفجوات الشفافة الصغيرة داخل الإطار الواحد (مثل الفراغ بين اليد والمعول)
            for i in range(1, sw - 8):
                if active_cols[i - 1] and not active_cols[i] and any(active_cols[i : i + 8]):
                    active_cols[i] = True

            frames = []
            in_sprite, start_x = False, 0
            for x, active in enumerate(active_cols):
                if active and not in_sprite:
                    in_sprite, start_x = True, x
                elif not active and in_sprite:
                    in_sprite = False
                    if x - start_x > 25:
                        sub = row_surf.subsurface(pygame.Rect(start_x, 0, x - start_x, row_h)).copy()
                        crop = sub.get_bounding_rect()
                        if crop.width > 10 and crop.height > 10:
                            sub = sub.subsurface(crop)
                            scale_ratio = target_h / max(1, sub.get_height())
                            scaled = pygame.transform.smoothscale(sub, (max(1, int(sub.get_width() * scale_ratio)), target_h))
                            canvas = pygame.Surface((self.char_size[0] * 2, self.char_size[1] + 20), pygame.SRCALPHA)
                            canvas.blit(scaled, scaled.get_rect(midbottom=(self.char_size[0], self.char_size[1] + 16)))
                            frames.append(canvas)

            result[key] = frames if frames else [self.sheet_anims["idle_down"][0]]
        return result

    def _load_water_sheet(self, base_name, rows=6, cols=6):
        """تقطيع لوحة حمل دلو الماء (الصفوف 0..3) وسكب الماء (الصف 4)."""
        path = self._find_path(base_name)
        if not path:
            return {}, {}
        sheet = self._clean_bg(pygame.image.load(path).convert_alpha())
        sw, sh = sheet.get_size()
        cw, rh = sw // cols, sh // rows
        target_h = int(self._get_target_height() * 1.08)

        dirs = ["down", "up", "right", "left"]
        walk_anims = {}
        pour_anims = {}

        # الصفوف 0..3: الوقوف والمشي بالدلو مرفوعاً
        for r, d in enumerate(dirs):
            frames = []
            for c in range(cols):
                sub = sheet.subsurface(pygame.Rect(c * cw, r * rh, cw, rh)).copy()
                crop = sub.get_bounding_rect()
                if crop.width > 8 and crop.height > 8:
                    sub = sub.subsurface(crop)
                    scale_ratio = target_h / max(1, sub.get_height())
                    scaled = pygame.transform.smoothscale(sub, (max(1, int(sub.get_width() * scale_ratio)), target_h))
                    canvas = pygame.Surface((self.char_size[0] * 2, self.char_size[1] + 20), pygame.SRCALPHA)
                    canvas.blit(scaled, scaled.get_rect(midbottom=(self.char_size[0], self.char_size[1] + 16)))
                    frames.append(canvas)
            walk_anims[f"water_{d}"] = frames if frames else [self.sheet_anims["idle_down"][0]]

        # الصف الخامس (r=4): إمالة الدلو وسكب الماء نحو اليمين
        pour_frames = []
        for c in range(cols):
            sub = sheet.subsurface(pygame.Rect(c * cw, 4 * rh, cw, rh)).copy()
            crop = sub.get_bounding_rect()
            if crop.width > 8 and crop.height > 8:
                sub = sub.subsurface(crop)
                scale_ratio = target_h / max(1, sub.get_height())
                scaled = pygame.transform.smoothscale(sub, (max(1, int(sub.get_width() * scale_ratio)), target_h))
                canvas = pygame.Surface((self.char_size[0] * 2, self.char_size[1] + 20), pygame.SRCALPHA)
                canvas.blit(scaled, scaled.get_rect(midbottom=(self.char_size[0], self.char_size[1] + 16)))
                pour_frames.append(canvas)

        if not pour_frames:
            pour_frames = walk_anims["water_right"]

        pour_right_frames = [pygame.transform.flip(f, True, False) for f in pour_frames]
        for d in dirs:
            pour_anims[f"water_{d}"] = pour_right_frames

        return walk_anims, pour_anims

    def _load_carry_sheet(self, base_name, rows=5, cols=6):
        """تقطيع لوحة حمل المحصول والبيض (4 صفوف للحمل + صف واحد للحصاد)."""
        path = self._find_path(base_name)
        if not path:
            return {}
        sheet = self._clean_bg(pygame.image.load(path).convert_alpha())
        sw, sh = sheet.get_size()
        cw, rh = sw // cols, sh // rows
        target_h = self._get_target_height()

        row_names = ["carry_down", "carry_up", "carry_right", "carry_left", "harvest"]
        result = {}
        for r, key in enumerate(row_names):
            frames = []
            for c in range(cols):
                sub = sheet.subsurface(pygame.Rect(c * cw, r * rh, cw, rh)).copy()
                crop = sub.get_bounding_rect()
                if crop.width > 8 and crop.height > 8:
                    sub = sub.subsurface(crop)
                    scale_ratio = target_h / max(1, sub.get_height())
                    scaled = pygame.transform.smoothscale(sub, (max(1, int(sub.get_width() * scale_ratio)), target_h))
                    canvas = pygame.Surface((self.char_size[0] * 2, self.char_size[1] + 20), pygame.SRCALPHA)
                    canvas.blit(scaled, scaled.get_rect(midbottom=(self.char_size[0], self.char_size[1] + 16)))
                    frames.append(canvas)

            # فصل إطار الوقوف (0) عن إطارات المشي (1..5)
            if key != "harvest" and len(frames) >= 4:
                result[f"{key}_idle"] = [frames[0]]
                result[key] = frames[1:]
            else:
                result[f"{key}_idle"] = frames[:1] if frames else [self.sheet_anims["idle_down"][0]]
                result[key] = frames if frames else [self.sheet_anims["idle_down"][0]]
        return result

    # ------------------------------------------------------------------
    # تشغيل الحركات وتحديث موقع الشخصية في كل إطار
    # ------------------------------------------------------------------
    def play_action(self, action_name, duration=0.85):
        """بدء حركة عمل مؤقتة (حفر، تمشيط، حصاد، أو سكب ماء)."""
        self.action = action_name
        self.action_duration = duration
        self.action_timer = duration

    def update(self, dt):
        """تحديث حركة الفلاحة وإطار الرسوم المتحركة بناءً على المهمة أو الوجهة."""
        crop = getattr(self, "carried_crop", "pumpkin")
        if crop == "carrot" and self.carrot_carry_anims:
            active_carry = self.carrot_carry_anims
        elif crop == "tomato" and self.tomato_carry_anims:
            active_carry = self.tomato_carry_anims
        elif crop == "egg" and self.egg_carry_anims:
            active_carry = self.egg_carry_anims
        else:
            active_carry = self.carry_anims

        # 1. تنفيذ حركات العمل في المكان
        if self.action_timer > 0:
            self.action_timer -= dt
            progress = max(0.0, min(0.99, 1.0 - (self.action_timer / self.action_duration)))

            if self.action == "hoe":
                frames = self.hoe_anims.get(f"hoe_{self.direction_name}", self.hoe_anims["hoe_down"])
                cycle = [0, 1, 2, 3, 4, 3, 4]
                self.image = frames[min(len(frames) - 1, cycle[int(progress * len(cycle)) % len(cycle)])]

            elif self.action == "rake":
                frames = self.hoe_anims.get(f"hoe_{self.direction_name}", self.hoe_anims["hoe_down"])
                cycle = [2, 3, 4, 3, 4]
                self.image = frames[min(len(frames) - 1, cycle[int(progress * len(cycle)) % len(cycle)])]

            elif self.action == "harvest":
                h_frames = active_carry.get("harvest") if active_carry else None
                if h_frames:
                    self.image = h_frames[int(progress * len(h_frames))]
                else:
                    frames = self.hoe_anims.get(f"hoe_{self.direction_name}", self.hoe_anims["hoe_down"])
                    self.image = frames[-1]

            elif self.action == "water":
                frames = self.water_pour_anims.get(f"water_{self.direction_name}", self.water_pour_anims["water_down"])
                self.image = frames[int(progress * len(frames))]

            if self.action_timer <= 0:
                self.action = None

        # 2. المشي نحو الهدف أو الوقوف في المكان
        else:
            diff = self.target_pos - self.pos
            dist = diff.length()
            if dist > 4:
                self.walk_time += dt
                direction = diff.normalize()
                next_pos = self.pos + direction * min(dist, self.speed * dt)

                # التحقق من حدود المزرعة والعوائق قبل التحرك
                foot_rect = pygame.Rect(0, 0, 24, 10)
                foot_rect.midbottom = (int(next_pos.x), int(next_pos.y))
                can_move = (70 <= next_pos.x <= 1130) and (230 <= next_pos.y <= 655)

                if can_move:
                    for obs in self.obstacles:
                        if foot_rect.colliderect(obs):
                            can_move = False
                            break

                if can_move:
                    self.pos = next_pos
                else:
                    self.target_pos = pygame.math.Vector2(self.pos)

                # تحديد اتجاه النظر أثناء المشي
                if abs(direction.x) > abs(direction.y) * 1.15:
                    self.direction_name = "left" if direction.x < 0 else "right"
                elif abs(direction.y) > abs(direction.x) * 1.15:
                    self.direction_name = "up" if direction.y < 0 else "down"

                # اختيار إطار المشي المناسب (مع محصول، مع دلو ماء، أو فارغ اليدين)
                if self.has_crop and active_carry:
                    c_frames = active_carry.get(f"carry_{self.direction_name}", active_carry.get("carry_down"))
                    self.image = c_frames[int(self.walk_time * 8.5) % len(c_frames)]
                elif self.has_water and self.water_walk_anims:
                    w_frames = self.water_walk_anims.get(f"water_{self.direction_name}", self.water_walk_anims["water_down"])
                    self.image = w_frames[int(self.walk_time * 5.2) % len(w_frames)]
                else:
                    frames = self.sheet_anims[f"walk_{self.direction_name}"]
                    self.image = frames[int(self.walk_time * 5.2) % len(frames)]
            else:
                self.pos = pygame.math.Vector2(self.target_pos)
                self.walk_time += dt
                if self.has_crop and active_carry:
                    idle_frames = active_carry.get(f"carry_{self.direction_name}_idle") or active_carry.get(f"carry_{self.direction_name}", active_carry.get("carry_down"))
                    self.image = idle_frames[0]
                elif self.has_water and self.water_walk_anims:
                    w_frames = self.water_walk_anims.get(f"water_{self.direction_name}", self.water_walk_anims["water_down"])
                    self.image = w_frames[0]
                else:
                    frames = self.sheet_anims[f"idle_{self.direction_name}"]
                    self.image = frames[int(self.walk_time * 2.5) % len(frames)]

        self.rect = self.image.get_rect(midbottom=(round(self.pos.x), round(self.pos.y)))
