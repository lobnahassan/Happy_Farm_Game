import os
import pygame
from setting import *

# ------------------------------------------------------------------
# دوال تحميل وتنظيف الصور والخلفيات
# ------------------------------------------------------------------
def load_img(folder, filename, size=None):
    """تحميل صورة من مجلد graphics مع إمكانية تغيير مقاسها."""
    path = os.path.join("graphics", folder, filename)
    if os.path.exists(path):
        img = pygame.image.load(path).convert_alpha()
        if size:
            img = pygame.transform.smoothscale(img, size)
        return img
    return None

def _flood_clean_bg(img, is_bg_fn):
    """إزالة الخلفية المتصلة بالزوايا الأربع للصورة وقص الحواف الشفافة الزائدة."""
    w, h = img.get_size()
    visited = set()
    stack = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]

    while stack:
        x, y = stack.pop()
        if (x, y) in visited or not (0 <= x < w and 0 <= y < h):
            continue
        visited.add((x, y))
        r, g, b, a = img.get_at((x, y))
        if is_bg_fn(r, g, b, a):
            img.set_at((x, y), (0, 0, 0, 0))
            stack.extend([(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)])

    crop = img.get_bounding_rect()
    if crop.width > 0 and crop.height > 0:
        img = img.subsurface(crop)
    return img

def load_clean_icon(filename, size=(22, 22), dark_bg=False):
    """تنظيف خلفية أيقونات التنبيه (الماء، المجرفة، اليد) وضبط مقاسها."""
    base, _ = os.path.splitext(filename)
    for ext in (".png", ".jpg", ".jpeg"):
        raw = load_img("icons", base + ext)
        if raw is not None:
            img = _flood_clean_bg(
                raw.convert_alpha(),
                lambda r, g, b, a: (r < 35 and g < 35 and b < 35) if dark_bg else (r > 210 and g > 210 and b > 210),
            )
            return pygame.transform.smoothscale(img, size)
    return None

def load_uniform_stage(filename, target_w=88, angle=0):
    """تحميل وتنظيف صور مراحل نمو المحاصيل (@128) وتوحيد عرضها."""
    base, _ = os.path.splitext(filename)
    is_seed = "seed" in base
    for ext in (".png", ".jpg", ".jpeg"):
        raw = load_img("crops", base + ext)
        if raw is not None:
            img = raw.convert_alpha()
            w, h = img.get_size()
            for x in range(w):
                for y in range(h):
                    r, g, b, a = img.get_at((x, y))
                    if a < 240:
                        img.set_at((x, y), (0, 0, 0, 0))
                    elif is_seed:
                        # إزالة الخلفية البيضاء والرمادية مع الحفاظ على البذور الصفراء
                        if r > 175 and g > 175 and b > 175 and (r - b) < 30:
                            img.set_at((x, y), (0, 0, 0, 0))
                    else:
                        # إزالة البكسلات البيضاء والرمادية الفاتحة حتى بين الأوراق
                        if r > 175 and g > 175 and b > 175:
                            img.set_at((x, y), (0, 0, 0, 0))

            crop_rect = img.get_bounding_rect()
            if crop_rect.width > 0 and crop_rect.height > 0:
                img = img.subsurface(crop_rect)
                aspect = img.get_height() / max(1, img.get_width())
                new_h = max(1, int(target_w * aspect))
                scaled = pygame.transform.smoothscale(img, (target_w, new_h))
                return pygame.transform.rotozoom(scaled, angle, 1.0) if angle != 0 else scaled
    return None

# ------------------------------------------------------------------
# بناء خلفية أرض المزرعة وعناصرها الثابتة
# ------------------------------------------------------------------
def create_farm_background(screen_w, screen_h):
    """بناء أرضية المزرعة الأيزومترية مع الساحة الترابية، الطريق، السياج، والأشجار."""
    bg = pygame.Surface((screen_w, screen_h))
    bg.fill((118, 178, 56))

    grass = load_img("tiles", "grass@128.png", (128, 64))
    grass_fl = load_img("tiles", "grass_flowers@128.png", (128, 64))

    # 1. رصف كامل الأرضية ببلاطات العشب الأيزومترية
    tile_w, tile_h = 128, 64
    for row in range(-2, screen_h // (tile_h // 2) + 4):
        for col in range(-2, screen_w // tile_w + 4):
            sx = col * tile_w + (tile_w // 2 if row % 2 else 0)
            sy = row * (tile_h // 2)
            if grass:
                tile = grass_fl if (grass_fl and (row * 7 + col * 13) % 9 == 0) else grass
                bg.blit(tile, (sx, sy))

    # 2. رسم الساحة الترابية الدائرية في الوسط والطريق الأفقي جهة اليمين
    sand_col = (224, 198, 138)
    border_col = (182, 148, 88)
    yard_rect = pygame.Rect(330, 225, 360, 230)
    road_rect = pygame.Rect(650, 290, screen_w - 640, 96)

    pygame.draw.ellipse(bg, border_col, yard_rect.inflate(8, 8))
    pygame.draw.rect(bg, border_col, road_rect.inflate(0, 8))
    pygame.draw.ellipse(bg, sand_col, yard_rect)
    pygame.draw.rect(bg, sand_col, road_rect)

    # 3. رسم السياج الخشبي المتصل على جانبي الطريق
    post_img = load_img("fence", "fence_00@128.png", (38, 46))
    for sy_fence in (256, 368):
        pygame.draw.rect(bg, (168, 112, 62), (735, sy_fence + 14, screen_w - 735, 8))
        pygame.draw.rect(bg, (115, 72, 36), (735, sy_fence + 14, screen_w - 735, 8), 1)
        pygame.draw.rect(bg, (168, 112, 62), (735, sy_fence + 28, screen_w - 735, 8))
        pygame.draw.rect(bg, (115, 72, 36), (735, sy_fence + 28, screen_w - 735, 8), 1)
        if post_img:
            for fx in range(725, screen_w, 56):
                bg.blit(post_img, (fx, sy_fence))

    # 4. إضافة الأشجار وبالات القش وجذع الشجرة والشجيرات
    apple_tree = load_img("nature", "apple_tree@256.png", (125, 145))
    round_tree = load_img("nature", "tree_round@256.png", (120, 140))
    berry_bush = load_img("nature", "berry_bush@128.png", (68, 56))
    stump = load_img("nature", "stump@128.png", (92, 74))
    hay_bales = load_img("props", "hay_bales@128.png", (96, 78))

    if round_tree:
        bg.blit(round_tree, (35, 35))
        bg.blit(round_tree, (1055, 65))
    if apple_tree:
        bg.blit(apple_tree, (150, 20))
        bg.blit(apple_tree, (940, 25))
    if hay_bales:
        bg.blit(hay_bales, (215, 195))
    if stump:
        bg.blit(stump, (560, 150))
    if berry_bush:
        for bx, by in [(115, 465), (260, 525), (960, 495), (1070, 445)]:
            bg.blit(berry_bush, (bx, by))

    # 5. دوال مساعدة لرسم الحظيرة والسياج الأيزومتري المغلق
    def load_clean_prop(folder, filenames, size):
        for name in filenames:
            raw = load_img(folder, name)
            if raw is not None:
                img = _flood_clean_bg(
                    raw.convert_alpha(),
                    lambda r, g, b, a: a < 230 or (r > 230 and g > 230 and b > 230),
                )
                return pygame.transform.smoothscale(img, size)
        return None

    def draw_iso_post(surf, px, py):
        w_body, w_cap, w_dark = (204, 144, 76), (235, 180, 108), (112, 62, 24)
        pygame.draw.rect(surf, w_body, (px - 7, py - 24, 14, 26), border_radius=2)
        pygame.draw.rect(surf, w_dark, (px - 7, py - 24, 14, 26), 2, border_radius=2)
        pygame.draw.rect(surf, w_cap, (px - 9, py - 29, 18, 7), border_radius=2)
        pygame.draw.rect(surf, w_dark, (px - 9, py - 29, 18, 7), 2, border_radius=2)

    def draw_iso_rails(surf, p1, p2):
        w_rail, w_dark = (218, 158, 86), (112, 62, 24)
        for dy in (-18, -9):
            a = (p1[0], p1[1] + dy)
            b = (p2[0], p2[1] + dy)
            pygame.draw.line(surf, w_dark, a, b, 7)
            pygame.draw.line(surf, w_rail, a, b, 3)

    closed_house = load_clean_prop("buildings", ("coop_closed_custom.png", "coop_closed@128.png", "barn_closed@128.png"), (144, 118))
    flower_box = load_clean_prop("props", ("flower_planter@128.png",), (62, 46))
    trough_img = load_img("props", "water_trough@128.png", (58, 46))

    # إحداثيات أعمدة السياج الأيزومتري المغلق
    top_left_posts = [(265 + i * 42, 130 - i * 21) for i in range(5)]
    top_right_posts = [(433 + i * 42, 46 + i * 21) for i in range(5)]
    bot_left_posts = [(265 + i * 42, 130 + i * 21) for i in range(5)]
    bot_right_posts = [(601 - i * 42, 130 + i * 21) for i in range(5)]

    # أ) رسم السياج الخلفي
    for idx in range(len(top_left_posts) - 1):
        draw_iso_rails(bg, top_left_posts[idx], top_left_posts[idx + 1])
    for idx in range(len(top_right_posts) - 1):
        draw_iso_rails(bg, top_right_posts[idx], top_right_posts[idx + 1])
    for pt in top_left_posts + top_right_posts[1:]:
        draw_iso_post(bg, pt[0], pt[1])

    # ب) رسم الحظيرة وحوض الماء وحوض الزهور
    if trough_img:
        bg.blit(trough_img, (295, 105))
    if closed_house:
        bg.blit(closed_house, (345, 42))
    if flower_box:
        bg.blit(flower_box, (380, 147))

    # ج) رسم السياج الأمامي
    for idx in range(len(bot_left_posts) - 1):
        draw_iso_rails(bg, bot_left_posts[idx], bot_left_posts[idx + 1])
    for idx in range(len(bot_right_posts) - 1):
        draw_iso_rails(bg, bot_right_posts[idx], bot_right_posts[idx + 1])
    for pt in bot_left_posts + bot_right_posts[:-1]:
        draw_iso_post(bg, pt[0], pt[1])

    return bg

# ------------------------------------------------------------------
# فئة حوض الزراعة (Plot) ومراحل نمو المحاصيل
# ------------------------------------------------------------------
class Plot:
    """يمثل حوض الزراعة الواحد ومراحل نموه (بذور، سقي، تمشيط، نضج، وحصاد)."""

    def __init__(self, x, y):
        self.center = (x, y)
        self.rect = pygame.Rect(x - 36, y - 22, 72, 44)
        self.state = "empty"
        self.timer = 0.0

        # البلاطة المسطحة للحوض الفارغ
        raw_dry = load_img("tiles", "tilled_dry@128.png", (102, 52))
        self.dry_tile = pygame.transform.flip(raw_dry, True, False) if raw_dry else None

        # صور مراحل نمو اليقطين الافتراضية بعرض موحد (88 بكسل)
        self.seeds_img = load_uniform_stage("pumpkin_seed@128.png", 88, 0)
        self.custom_sprout = load_uniform_stage("pumpkin_sprout@128.png", 88, 0)
        self.young_img = load_uniform_stage("pumpkin_young@128.png", 88, 0)
        self.ripe_img = load_uniform_stage("pumpkin_ripe@128.png", 88, 0)

        # أيقونات التنبيه فوق الحوض
        self.water_icon = load_clean_icon("bucket.png", (22, 22), dark_bg=False)
        self.shovel_icon = load_clean_icon("shovel.png", (22, 22), dark_bg=True)
        self.hand_icon = load_clean_icon("hand.png", (22, 22), dark_bg=False)

    def update(self, dt):
        """تحديث مؤقت انتقال المحصول من مرحلة إلى أخرى."""
        if self.state == "planted":
            self.timer += dt
            if self.timer >= 0.4:
                self.state = "needs_water"
                self.timer = 0.0
        elif self.state == "watered":
            self.timer += dt
            if self.timer >= 1.2:
                self.state = "needs_rake"
                self.timer = 0.0
        elif self.state == "growing":
            self.timer += dt
            if self.timer >= 1.4:
                self.state = "ready"
                self.timer = 0.0

    def draw_bubble(self, surface, cx, cy, kind):
        """رسم فقاعة التنبيه البيضاء فوق مركز الحوض (سقي / تمشيط / حصاد)."""
        bx, by = cx, cy - 46
        pygame.draw.circle(surface, WHITE, (bx, by), 14)
        pygame.draw.circle(surface, WOOD_DARK, (bx, by), 14, 2)

        if kind == "water" and self.water_icon:
            surface.blit(self.water_icon, self.water_icon.get_rect(center=(bx, by)))
        elif kind == "rake" and self.shovel_icon:
            surface.blit(self.shovel_icon, self.shovel_icon.get_rect(center=(bx, by)))
        elif kind == "hand":
            if self.hand_icon:
                surface.blit(self.hand_icon, self.hand_icon.get_rect(center=(bx, by)))
            else:
                pygame.draw.ellipse(surface, (255, 205, 165), (bx - 5, by - 1, 10, 9))

    def draw(self, surface):
        """رسم الحوض والمرحلة الحالية للنبات بمحاذاة ثابتة من الأسفل."""
        cx, cy = self.center

        if self.state in ("empty", "digging"):
            if self.dry_tile:
                surface.blit(self.dry_tile, self.dry_tile.get_rect(center=(cx, cy)))
            return

        base_pos = (cx, cy + 24)

        if self.state == "planted" and self.seeds_img:
            surface.blit(self.seeds_img, self.seeds_img.get_rect(midbottom=base_pos))
        elif self.state == "needs_water":
            if self.seeds_img:
                surface.blit(self.seeds_img, self.seeds_img.get_rect(midbottom=base_pos))
            self.draw_bubble(surface, cx, cy, "water")
        elif self.state == "watered" and self.custom_sprout:
            surface.blit(self.custom_sprout, self.custom_sprout.get_rect(midbottom=base_pos))
        elif self.state == "needs_rake":
            if self.custom_sprout:
                surface.blit(self.custom_sprout, self.custom_sprout.get_rect(midbottom=base_pos))
            self.draw_bubble(surface, cx, cy, "rake")
        elif self.state == "growing" and self.young_img:
            surface.blit(self.young_img, self.young_img.get_rect(midbottom=base_pos))
        elif self.state == "ready":
            if self.ripe_img:
                surface.blit(self.ripe_img, self.ripe_img.get_rect(midbottom=base_pos))
            self.draw_bubble(surface, cx, cy, "hand")
