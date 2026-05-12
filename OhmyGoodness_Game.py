import math
import os
import random
import sys
import time
from dataclasses import dataclass
from typing import Optional

import pygame

from voice_input import VoiceInputManager, VoiceState
import pytmx
from map_data import (
    REGIONS, SPAWN_POINTS, SPECIAL_ZONES, WALKABLE,
    point_in_region, get_region_by_id, get_region_center,
)

try:
    import numpy as np  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    np = None
# -----------------------------
# Game Constants
# -----------------------------
WIDTH, HEIGHT = 1024, 720
FPS = 60

PLAYER_SPEED = 120
TMX_PLAYER_SPEED = 50  # Lower speed for TMX map movement.
RUN_MULTIPLIER = 1.6
SMALL_VISION = 155
BACKGROUND_COLOR = (22, 18, 12)   # sepia dark

MONSTER_LIFESPAN_MIN = 10.0
MONSTER_LIFESPAN_MAX = 30.0
MONSTER_ATTACK_RANGE = 20

# Asset paths
ASSET_DIR = "assets"
PLAYER_ASSET = os.path.join(ASSET_DIR, "player.png")
MONSTER_ASSETS = {
    "Brute": os.path.join(ASSET_DIR, "monster_brute.png"),
    "Seeker": os.path.join(ASSET_DIR, "monster_seeker.png"),
    "Lurker": os.path.join(ASSET_DIR, "monster_lurker.png"),
}
ITEM_ASSETS = {
    "sword": os.path.join(ASSET_DIR, "item_sword.png"),
    "smoke": os.path.join(ASSET_DIR, "item_smoke.png"),
    "monster_food": os.path.join(ASSET_DIR, "item_food.png"),
    "armor": os.path.join(ASSET_DIR, "item_armor.png"),
}
OBSTACLE_ASSETS = {
    "bush": os.path.join(ASSET_DIR, "obstacle_bush.png"),
    "box": os.path.join(ASSET_DIR, "obstacle_box.png"),
}

# Voice
VOICE_WAKE_WORD = "bobby"
VOICE_SIMULATE_LAG_SECONDS = 0.0
VOICE_COMMAND_INTERVAL_SECONDS = 0.5
VOICE_LEVEL_EMA_ALPHA = 0.2

LEVEL_DURATION_SECONDS = 90.0
COUNTDOWN_STEP_SECONDS = 1.0
COUNTDOWN_SEQUENCE = ["3", "2", "1", "GO!"]
SOUND_VOLUME = 0.5
MUSIC_VOLUME = 0.35
MUSIC_VOLUME_STEP = 0.05
MUSIC_MENU_PATH = r"C:\Users\cocoj\source\repos\OhmyGoodness_Game\Music\anotherkindofworldmix3.ogg"
MUSIC_GAME_PATH = r"C:\Users\cocoj\source\repos\OhmyGoodness_Game\Music\anotherkindofworldmix3.ogg"

SOURCE_TILE_SIZE = 16
DRAW_TILE_SIZE = 48  # Adjust display size here (TMX render + dungeon scale)
MAP_SCALE = DRAW_TILE_SIZE / SOURCE_TILE_SIZE  # TMX render scale factor.
DUNGEON_TILESET_PATH = os.path.join("tiles", "dungeon_tiles.png")
# Tile coordinates (col, row) in the tileset; change these to pick different tiles.
DUNGEON_FLOOR_TILE = (0, 0)
DUNGEON_WALL_TILE = (1, 0)
DUNGEON_LAYOUT = [  # Edit the maze layout here.
    "###############",
    "#B....#....G..#",
    "#.###.#.###.#.#",
    "#.....#..G..#.#",
    "#.#####.#####.#",
    "#.......G.....#",
    "###############",
]
TMX_MAP_PATH = r"C:\Users\cocoj\OneDrive\Desktop\OhmyGoodness_Game\Game Map.tmx"
PLAYER_HITBOX_SIZE = 7  # Bobby collision size for TMX maps.
PLAYER_DRAW_SIZE = 24  # Bobby visual size for TMX maps.

ITEM_SPAWN_MIN = 8.0
ITEM_SPAWN_MAX = 14.0
ITEM_LIFETIME = 12.0

OBSTACLE_SPAWN_MIN = 6.0
OBSTACLE_SPAWN_MAX = 9.0
OBSTACLE_LIFETIME_MIN = 7.0
OBSTACLE_LIFETIME_MAX = 12.0

FREEZE_DURATION = 2.5
FREEZE_COOLDOWN = 8.0

SWORD_DURATION = 6.0
SMOKE_DURATION = 6.0
LURE_DURATION = 6.0

PLAYER_COLOR = (100, 200, 255)
PLAYER_FACING_COLOR = (255, 255, 180)
MONSTER_COLOR = (200, 50, 50)

# ---- Sepia / Parchment Palette (Sprint 1) ----
SEPIA_DARKEST   = (22,  18,  12)    # near-black background
SEPIA_DARK      = (42,  36,  24)    # dark floor
SEPIA_MID       = (76,  66,  48)    # stone mid-tone
SEPIA_STONE     = (108, 96,  70)    # aged stone surface
SEPIA_PAPER     = (192, 174, 136)   # parchment
SEPIA_HIGHLIGHT = (228, 210, 168)   # bright parchment
SEPIA_GOLD      = (200, 162, 40)    # treasure / reward
SEPIA_DANGER    = (160, 40,  30)    # enemy / danger accent
LANTERN_COLOR   = (255, 190, 80)    # warm lantern glow

# ---- Dash / Game-feel (Sprint 3) ----
DASH_COOLDOWN    = 0.65   # seconds between dashes
DASH_DURATION    = 0.16   # seconds the dash lasts
DASH_SPEED       = 420    # pixels/s during dash
IFRAMES_DURATION = 0.35   # invincibility after taking a hit

# ---- Screen shake ----
SHAKE_HIT_INTENSITY  = 5
SHAKE_HIT_DURATION   = 0.18
SHAKE_KILL_INTENSITY = 8
SHAKE_KILL_DURATION  = 0.22

# ---- Progression / Coins (Sprint 2) ----
COIN_GHOST_REWARD   = 5
COIN_MONSTER_REWARD = 10
MAX_HEALTH          = 3    # hearts

# World map constants
WORLD_MAP_W = 840
WORLD_MAP_H = 1020
WORLD_OFFSET_X = (WIDTH - WORLD_MAP_W) // 2  # center horizontally = 92px

# Terrain colours for each region type
WORLD_TERRAIN_COLORS = {
    "forest": (22,  52,  18),
    "path":   (128, 106, 70),
    "floor":  (70,  66,  60),
    "water":  (10,  26,  68),
    "tower":  (112,  96, 44),
    "void":   (4,    4,   8),
}
WORLD_BORDER_COLORS = {
    "forest": (14,  36,  10),
    "path":   (90,  76,  48),
    "floor":  (48,  46,  42),
    "water":  (6,   18,  52),
    "tower":  (80,  68,  28),
    "void":   (0,    0,   0),
}


# -----------------------------
# Command State
# -----------------------------
@dataclass
class CommandState:
    move_up: bool = False
    move_down: bool = False
    move_left: bool = False
    move_right: bool = False
    run: bool = False
    hide: bool = False
    use_item: bool = False  # one-shot
    freeze: bool = False  # one-shot
    turn_around_requested: bool = False  # one-shot
    dash: bool = False  # one-shot


# -----------------------------
# Data Objects
# -----------------------------
@dataclass
class ItemPickup:
    kind: str
    rect: pygame.Rect
    ttl: float


@dataclass
class Obstacle:
    kind: str
    rect: pygame.Rect
    ttl: float


@dataclass
class Particle:
    pos: list[float]
    vel: list[float]
    radius: float
    life: float
    color: tuple[int, int, int, int]


class GameState:
    HOME = "HOME"
    PLAYING = "PLAYING"
    PAUSED = "PAUSED"
    LEVEL_COMPLETE = "LEVEL_COMPLETE"
    SETTINGS = "SETTINGS"


class Button:
    def __init__(
        self,
        rect: pygame.Rect,
        label: str,
        font: pygame.font.Font,
        base_color: tuple[int, int, int],
        hover_color: tuple[int, int, int],
        text_color: tuple[int, int, int] = (235, 235, 235),
        outline_color: tuple[int, int, int] = (255, 220, 120),
    ):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.font = font
        self.base_color = base_color
        self.hover_color = hover_color
        self.text_color = text_color
        self.outline_color = outline_color
        self.hovered = False
        self.focused = False
        self.disabled = False

    def draw(self, surface: pygame.Surface):
        color = self.hover_color if self.hovered else self.base_color
        if self.disabled:
            color = (60, 60, 70)
        pygame.draw.rect(surface, color, self.rect, border_radius=6)
        pygame.draw.rect(surface, (20, 20, 30), self.rect, 2, border_radius=6)
        if self.focused and not self.disabled:
            pygame.draw.rect(surface, self.outline_color, self.rect.inflate(6, 6), 2, border_radius=8)
        text = self.font.render(self.label, True, self.text_color)
        surface.blit(text, text.get_rect(center=self.rect.center))

    def contains(self, pos: tuple[int, int]) -> bool:
        return self.rect.collidepoint(pos)


class AudioManager:
    def __init__(self, volume: float = SOUND_VOLUME, music_volume: float = MUSIC_VOLUME):
        self.available = False
        self.volume = volume
        self.music_volume = music_volume
        self.music_enabled = True
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self.music_sounds: dict[str, pygame.mixer.Sound] = {}
        self.music_channel: Optional[pygame.mixer.Channel] = None
        self.music_mode: Optional[str] = None
        self.last_play: dict[str, float] = {}
        self.cooldowns = {
            "ui_hover": 0.15,
            "ui_click": 0.05,
            "countdown_beep": 0.2,
            "countdown_go": 0.2,
            "level_pass": 0.6,
        }
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=1)
            self.available = True
        except Exception:
            self.available = False
            return
        print(f"[audio] mixer init: {pygame.mixer.get_init()}")
        self._load_sounds()
        self._load_music()
        print(f"[audio] music loaded: {list(self.music_sounds.keys())}")

    def _load_sounds(self):
        sound_dir = os.path.join(ASSET_DIR, "sounds")
        sound_files = {
            "level_pass": os.path.join(sound_dir, "level_pass.wav"),
            "ui_hover": os.path.join(sound_dir, "ui_hover.wav"),
            "ui_click": os.path.join(sound_dir, "ui_click.wav"),
            "countdown_beep": os.path.join(sound_dir, "countdown_beep.wav"),
            "countdown_go": os.path.join(sound_dir, "countdown_go.wav"),
        }
        for name, path in sound_files.items():
            if os.path.exists(path):
                try:
                    self.sounds[name] = pygame.mixer.Sound(path)
                    continue
                except Exception:
                    pass
            tone = self._make_placeholder_tone(name)
            if tone:
                self.sounds[name] = tone

    def _load_music(self):
        music_files = {
            "menu": MUSIC_MENU_PATH,
            "game": MUSIC_GAME_PATH,
        }
        for name, path in music_files.items():
            if os.path.exists(path):
                try:
                    self.music_sounds[name] = pygame.mixer.Sound(path)
                    continue
                except Exception:
                    pass
            tone = self._make_music_placeholder(name)
            if tone:
                self.music_sounds[name] = tone

    def _make_placeholder_tone(self, name: str) -> Optional[pygame.mixer.Sound]:
        if np is None:
            return None
        init = pygame.mixer.get_init()
        channels = init[2] if init else 2
        sample_rate = 44100
        if name == "level_pass":
            freqs = [523.25, 659.25, 783.99]
            duration = 0.12
        elif name == "ui_hover":
            freqs = [880.0]
            duration = 0.06
        elif name == "ui_click":
            freqs = [660.0]
            duration = 0.08
        elif name == "countdown_go":
            freqs = [740.0]
            duration = 0.15
        else:
            freqs = [520.0]
            duration = 0.12
        mono = self._tone_sequence(freqs, duration, sample_rate)
        mono = np.clip(mono, -32767, 32767).astype(np.int16)
        if channels == 2:
            tone = np.column_stack((mono, mono))
        else:
            tone = mono
        return pygame.sndarray.make_sound(tone)

    def _make_music_placeholder(self, name: str) -> Optional[pygame.mixer.Sound]:
        if np is None:
            return None
        init = pygame.mixer.get_init()
        channels = init[2] if init else 2
        sample_rate = 44100
        if name == "menu":
            freqs = [220.0, 277.18, 329.63]
            duration = 0.35
        else:
            freqs = [196.0, 246.94, 293.66]
            duration = 0.35
        mono = self._tone_sequence(freqs, duration, sample_rate)
        mono = np.clip(mono, -32767, 32767).astype(np.int16)
        if channels == 2:
            tone = np.column_stack((mono, mono))
        else:
            tone = mono
        return pygame.sndarray.make_sound(tone)

    def _tone_sequence(self, freqs: list[float], duration: float, sample_rate: int) -> "np.ndarray":
        segments = []
        for freq in freqs:
            t = np.linspace(0, duration, int(sample_rate * duration), False)
            wave = np.sin(2 * math.pi * freq * t) * 0.5
            segments.append(wave)
            gap = np.zeros(int(sample_rate * 0.02))
            segments.append(gap)
        merged = np.concatenate(segments)
        return (merged * 32767).astype(np.int16)

    def play(self, name: str):
        if not self.available:
            return
        sound = self.sounds.get(name)
        if not sound:
            return
        now = time.perf_counter()
        cooldown = self.cooldowns.get(name, 0.0)
        last = self.last_play.get(name, 0.0)
        if now - last < cooldown:
            return
        self.last_play[name] = now
        sound.set_volume(self.volume)
        sound.play()

    def play_music(self, mode: str):
        if not self.available or not self.music_enabled:
            return
        if mode == self.music_mode:
            return
        sound = self.music_sounds.get(mode)
        if not sound:
            return
        if self.music_channel and self.music_channel.get_busy():
            self.music_channel.stop()
        self.music_channel = pygame.mixer.find_channel(True)
        if not self.music_channel:
            return
        self.music_channel.set_volume(self.music_volume)
        self.music_channel.play(sound, loops=-1)
        self.music_mode = mode

    def set_music_volume(self, value: float):
        self.music_volume = max(0.0, min(1.0, value))
        if self.music_channel:
            self.music_channel.set_volume(self.music_volume)

    def toggle_music(self):
        self.music_enabled = not self.music_enabled
        if self.music_enabled and self.music_mode:
            # Resume music if it was playing
            if self.music_channel and not self.music_channel.get_busy():
                self.music_channel.set_volume(self.music_volume)
                self.music_channel.play(self.music_sounds[self.music_mode], loops=-1)
        elif not self.music_enabled and self.music_channel:
            # Stop music when disabled
            self.music_channel.stop()


class RunManager:
    def __init__(self, level_duration: float, countdown_step: float):
        self.level_duration = level_duration
        self.countdown_step = countdown_step
        self.active_play_time = 0.0
        self.completed = False
        self.countdown_active = False
        self.countdown_start = 0.0
        self._last_tick: Optional[float] = None

    def reset(self):
        self.active_play_time = 0.0
        self.completed = False
        self.countdown_active = False
        self.countdown_start = 0.0
        self._last_tick = None

    def start_countdown(self, now: float):
        self.countdown_active = True
        self.countdown_start = now
        self._last_tick = None

    def stop_countdown(self):
        self.countdown_active = False
        self._last_tick = None

    def update_timer(self, now: float, allow_timer: bool):
        if not allow_timer:
            self._last_tick = now
            return
        if self._last_tick is None:
            self._last_tick = now
            return
        self.active_play_time += now - self._last_tick
        self._last_tick = now
        if self.active_play_time >= self.level_duration:
            self.active_play_time = self.level_duration
            self.completed = True

    def countdown_index(self, now: float) -> Optional[int]:
        if not self.countdown_active:
            return None
        elapsed = now - self.countdown_start
        index = int(elapsed // self.countdown_step)
        if index >= len(COUNTDOWN_SEQUENCE):
            return None
        return index

    def countdown_text(self, now: float) -> Optional[str]:
        index = self.countdown_index(now)
        if index is None:
            return None
        return COUNTDOWN_SEQUENCE[index]



# -----------------------------
# Player
# -----------------------------
class Player:
    def __init__(self, x, y, size=32):
        self.size = size
        self.rect = pygame.Rect(0, 0, size, size)
        self.rect.center = (x, y)
        self.facing = pygame.math.Vector2(0, -1)
        self.is_hidden = False
        self.armor_hits = 0
        self.smoke_timer = 0.0
        self.sword_timer = 0.0
        self.lure_rect: Optional[pygame.Rect] = None
        self.lure_timer = 0.0
        # Sprint 2/3 additions
        self.health = MAX_HEALTH          # hearts
        self.coins = 0                    # per-run coin count
        self.iframes = 0.0                # invincibility timer after hit
        self.dash_timer = 0.0             # active dash time remaining
        self.dash_cooldown_timer = 0.0    # cooldown between dashes
        self.dash_vel = pygame.math.Vector2(0, 0)
        self.hurt_flash = 0.0             # red flash timer on hit

    def update(self, dt, commands: CommandState, speed_override: Optional[float] = None) -> bool:
        """Update player; return True if player moved this frame."""
        # ---- Dash initiation ----
        if commands.dash and self.dash_cooldown_timer <= 0 and self.dash_timer <= 0:
            self.dash_vel = pygame.math.Vector2(self.facing)
            if self.dash_vel.length_squared() == 0:
                self.dash_vel = pygame.math.Vector2(0, -1)
            self.dash_timer = DASH_DURATION
            self.dash_cooldown_timer = DASH_COOLDOWN
            self.iframes = IFRAMES_DURATION
        commands.dash = False

        move_dir = pygame.math.Vector2(0, 0)
        if commands.move_up:    move_dir.y -= 1
        if commands.move_down:  move_dir.y += 1
        if commands.move_left:  move_dir.x -= 1
        if commands.move_right: move_dir.x += 1

        moved = False

        if self.dash_timer > 0:
            # During dash: override movement with dash velocity
            self.rect.x += int(self.dash_vel.x * DASH_SPEED * dt)
            self.rect.y += int(self.dash_vel.y * DASH_SPEED * dt)
            self.dash_timer = max(0.0, self.dash_timer - dt)
            moved = True
        elif move_dir.length_squared() > 0:
            move_dir = move_dir.normalize()
            self.facing = move_dir
            base_speed = speed_override if speed_override is not None else PLAYER_SPEED
            speed = base_speed * (RUN_MULTIPLIER if commands.run else 1.0)
            displacement = move_dir * speed * dt
            self.rect.x += int(displacement.x)
            self.rect.y += int(displacement.y)
            moved = True

        # Bounds
        self.rect.left   = max(self.rect.left,   0)
        self.rect.right  = min(self.rect.right,  WIDTH)
        self.rect.top    = max(self.rect.top,    0)
        self.rect.bottom = min(self.rect.bottom, HEIGHT)

        if commands.turn_around_requested:
            self.facing *= -1

        # Timers
        if self.smoke_timer > 0:
            self.smoke_timer = max(0.0, self.smoke_timer - dt)
        if self.sword_timer > 0:
            self.sword_timer = max(0.0, self.sword_timer - dt)
        if self.lure_timer > 0:
            self.lure_timer = max(0.0, self.lure_timer - dt)
            if self.lure_timer <= 0:
                self.lure_rect = None
        if self.iframes > 0:
            self.iframes = max(0.0, self.iframes - dt)
        if self.dash_cooldown_timer > 0:
            self.dash_cooldown_timer = max(0.0, self.dash_cooldown_timer - dt)
        if self.hurt_flash > 0:
            self.hurt_flash = max(0.0, self.hurt_flash - dt)
        return moved

    def draw(self, surface, sprite: Optional[pygame.Surface] = None):
        angle = -self.facing.angle_to(pygame.math.Vector2(0, -1))
        if sprite:
            rot = pygame.transform.rotozoom(sprite, angle, 1.0)
            surface.blit(rot, rot.get_rect(center=self.rect.center))
        else:
            hurt_t = self.hurt_flash / 0.3 if self.hurt_flash > 0 else 0.0
            _draw_human_shape(surface, self.rect.centerx, self.rect.centery, hurt=hurt_t)

        # Dash afterimage trail
        if self.dash_timer > 0:
            trail = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
            pygame.draw.circle(trail, (*SEPIA_PAPER, 60), (self.size // 2, self.size // 2), self.size // 2)
            surface.blit(trail, (self.rect.x - int(self.dash_vel.x * 12),
                                 self.rect.y - int(self.dash_vel.y * 12)))



# -----------------------------
# Monster
# -----------------------------
class Monster:
    def __init__(self, target_player: Player):
        self.target_player = target_player
        self.rect = pygame.Rect(0, 0, 28, 28)
        self.type_name, self.speed = self.pick_type()
        self.spawn_at_edge()
        self.lifespan = random.uniform(MONSTER_LIFESPAN_MIN, MONSTER_LIFESPAN_MAX)

    def pick_type(self):
        choice = random.choice(["Brute", "Seeker", "Lurker"])
        if choice == "Brute":
            return "Brute (slow)", 90
        if choice == "Seeker":
            return "Seeker (fast/LOS)", 130
        return "Lurker (patient)", 70

    def spawn_at_edge(self):
        side = random.choice(["top", "bottom", "left", "right"])
        if side == "top":
            x, y = random.randint(0, WIDTH), 0
        elif side == "bottom":
            x, y = random.randint(0, WIDTH), HEIGHT
        elif side == "left":
            x, y = 0, random.randint(0, HEIGHT)
        else:
            x, y = WIDTH, random.randint(0, HEIGHT)
        self.rect.center = (x, y)

    def sees_player(self, player: Player, hidden: bool, smoke_active: bool) -> bool:
        if hidden or smoke_active:
            return False
        return True  # simple LOS proxy; obstacles handled via hidden flag

    def update(self, dt, hidden: bool, smoke_active: bool, player_moving: bool):
        if smoke_active:
            return

        player_pos = pygame.math.Vector2(self.target_player.rect.center)
        monster_pos = pygame.math.Vector2(self.rect.center)
        distance = player_pos.distance_to(monster_pos)
        sees = self.sees_player(self.target_player, hidden, smoke_active)

        # Lure overrides
        if self.target_player.lure_rect and self.target_player.lure_timer > 0:
            lure_vec = pygame.math.Vector2(self.target_player.lure_rect.center) - monster_pos
            if lure_vec.length_squared() > 1:
                lure_vec = lure_vec.normalize()
                monster_pos += lure_vec * self.speed * dt * 0.9
                self.rect.center = monster_pos
            return

        if not sees:
            # idle drift
            drift = pygame.math.Vector2(random.uniform(-1, 1), random.uniform(-1, 1))
            if drift.length_squared() > 0:
                drift = drift.normalize()
            monster_pos += drift * self.speed * dt * 0.4
            self.rect.center = monster_pos
            return

        direction = player_pos - monster_pos
        if direction.length_squared() > 0:
            direction = direction.normalize()

        if self.type_name.startswith("Lurker"):
            # Will creep close, hesitate if player is still
            if distance > MONSTER_ATTACK_RANGE * 3:
                monster_pos += direction * self.speed * dt
            else:
                if player_moving:
                    monster_pos += direction * self.speed * dt * 0.7
                else:
                    # back away a bit when player stays still
                    monster_pos -= direction * self.speed * dt * 0.4
        elif self.type_name.startswith("Seeker"):
            monster_pos += direction * self.speed * dt
        else:  # Brute
            monster_pos += direction * self.speed * dt * 0.75

        self.rect.center = monster_pos

    def can_attack(self, hidden: bool, smoke_active: bool, distance: float) -> bool:
        if hidden or smoke_active:
            return False
        return distance <= MONSTER_ATTACK_RANGE

    def draw(self, surface, sprite: Optional[pygame.Surface] = None):
        shadow = pygame.Surface((self.rect.width * 1.2, self.rect.height * 0.5), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 80), shadow.get_rect())
        shadow_rect = shadow.get_rect(center=(self.rect.centerx, self.rect.centery + 10))
        surface.blit(shadow, shadow_rect)

        if sprite:
            surface.blit(sprite, sprite.get_rect(center=self.rect.center))
        else:
            _draw_ghost_shape(surface, self.rect.centerx, self.rect.centery, self.rect.width // 2, GHOST_COLORS[0])


# -----------------------------
# Dungeon Ghost
# -----------------------------
def _draw_human_shape(surface: pygame.Surface, cx: int, cy: int, hurt: float = 0.0):
    """Draw a pixel-art human character centered at (cx, cy).
    hurt: 0..1 flash intensity for damage feedback."""
    # Sepia-toned palette
    skin    = (198, 158, 112)
    hair    = (60,  44,  28)
    coat    = (62,  52,  38)     # dark coat / cloak
    shirt   = (92,  78,  56)     # lighter inner shirt
    pants   = (42,  36,  26)
    outline = (22,  18,  12)

    # Shadow
    shad = pygame.Surface((26, 8), pygame.SRCALPHA)
    pygame.draw.ellipse(shad, (0, 0, 0, 60), shad.get_rect())
    surface.blit(shad, (cx - 13, cy + 14))

    # Legs
    pygame.draw.rect(surface, outline, pygame.Rect(cx - 10, cy + 7,  9, 16))
    pygame.draw.rect(surface, outline, pygame.Rect(cx +  2, cy + 7,  9, 16))
    pygame.draw.rect(surface, pants,   pygame.Rect(cx -  9, cy + 8,  7, 14))
    pygame.draw.rect(surface, pants,   pygame.Rect(cx +  3, cy + 8,  7, 14))

    # Torso / coat
    pygame.draw.rect(surface, outline, pygame.Rect(cx - 11, cy - 9,  22, 18), border_radius=2)
    pygame.draw.rect(surface, coat,    pygame.Rect(cx - 10, cy - 8,  20, 16), border_radius=2)
    # Shirt stripe
    pygame.draw.rect(surface, shirt,   pygame.Rect(cx -  4, cy - 8,   8, 16))

    # Arms
    pygame.draw.rect(surface, outline, pygame.Rect(cx - 15, cy - 5,  6, 13))
    pygame.draw.rect(surface, outline, pygame.Rect(cx +  9, cy - 5,  6, 13))
    pygame.draw.rect(surface, skin,    pygame.Rect(cx - 14, cy - 4,  4, 11))
    pygame.draw.rect(surface, skin,    pygame.Rect(cx + 10, cy - 4,  4, 11))

    # Head
    pygame.draw.circle(surface, outline, (cx, cy - 17), 9)
    pygame.draw.circle(surface, skin,    (cx, cy - 17), 8)
    # Hair band
    pygame.draw.arc(surface, hair, pygame.Rect(cx - 8, cy - 26, 16, 14), 0, math.pi, 4)
    # Eyes
    pygame.draw.circle(surface, outline, (cx - 3, cy - 18), 2)
    pygame.draw.circle(surface, outline, (cx + 3, cy - 18), 2)
    pygame.draw.circle(surface, (220, 200, 160), (cx - 3, cy - 18), 1)
    pygame.draw.circle(surface, (220, 200, 160), (cx + 3, cy - 18), 1)

    # Hurt flash — red tint overlay
    if hurt > 0:
        flash = pygame.Surface((28, 40), pygame.SRCALPHA)
        flash.fill((200, 40, 40, int(hurt * 160)))
        surface.blit(flash, (cx - 14, cy - 26))


GHOST_COLORS = [
    (220, 60,  60),   # Red
    (60,  200, 80),   # Green
    (60,  120, 230),  # Blue
]


def _draw_ghost_shape(surface: pygame.Surface, cx: int, cy: int, r: int, color: tuple,
                      charging: bool = False, dormant: bool = False):
    """Draw a detailed ghost sprite centered at (cx, cy).
    charging: red pre-charge glow; dormant: dim/faded."""
    t = pygame.time.get_ticks() / 1000.0
    bob = int(math.sin(t * 3.0 + cx * 0.05) * 2)  # subtle floating bob
    cy_draw = cy + bob

    # --- Outer glow ---
    glow_alpha = 20 if dormant else (80 if charging else 45)
    glow_color = (200, 30, 30) if charging else color
    glow_r = r * 3
    glow = pygame.Surface((glow_r * 2, glow_r * 2), pygame.SRCALPHA)
    pygame.draw.circle(glow, (*glow_color, glow_alpha), (glow_r, glow_r), glow_r)
    surface.blit(glow, (cx - glow_r, cy_draw - glow_r))

    body_color = tuple(max(30, c // 3) for c in color) if dormant else color
    dark_color = tuple(max(10, c // 2) for c in body_color)

    # --- Shadow on floor ---
    shad = pygame.Surface((r * 3, r), pygame.SRCALPHA)
    pygame.draw.ellipse(shad, (0, 0, 0, 50), shad.get_rect())
    surface.blit(shad, (cx - r * 3 // 2, cy + r))

    # --- Body: dome + rectangle + wavy hem ---
    pygame.draw.circle(surface, dark_color, (cx, cy_draw), r + 1)   # outline
    pygame.draw.circle(surface, body_color, (cx, cy_draw), r)        # dome
    pygame.draw.rect(surface, dark_color, (cx - r - 1, cy_draw, r * 2 + 2, r + 2))
    pygame.draw.rect(surface, body_color, (cx - r, cy_draw, r * 2, r))

    # Hem bumps (wavy bottom)
    bump_r = max(2, r // 3)
    n_bumps = max(3, r // bump_r)
    total_w = r * 2
    for i in range(n_bumps):
        bx = cx - r + int(total_w * (i + 0.5) / n_bumps)
        by = cy_draw + r
        pygame.draw.circle(surface, dark_color, (bx, by + 1), bump_r)
        pygame.draw.circle(surface, body_color, (bx, by), bump_r)

    # Highlight sheen
    hi = tuple(min(255, c + 70) for c in body_color)
    pygame.draw.circle(surface, hi, (cx - r // 3, cy_draw - r // 3), max(2, r // 4))

    # --- Eyes ---
    eye_off = max(2, r // 3)
    eye_r   = max(2, r // 3)
    eye_y   = cy_draw - r // 4
    for ex in (cx - eye_off, cx + eye_off):
        pygame.draw.circle(surface, (240, 235, 210), (ex, eye_y), eye_r)
        pygame.draw.circle(surface, (15, 10, 5),     (ex, eye_y), max(1, eye_r - 1))
        # Glint
        pygame.draw.circle(surface, (255, 255, 240), (ex - 1, eye_y - 1), max(1, eye_r // 3))

    # --- Charge telegraph: pulsing red ring ---
    if charging:
        pulse = int(abs(math.sin(t * 8)) * 40 + 30)
        charge_surf = pygame.Surface((r * 5, r * 5), pygame.SRCALPHA)
        pygame.draw.circle(charge_surf, (220, 40, 40, pulse),
                           (r * 5 // 2, r * 5 // 2), r * 2, 2)
        surface.blit(charge_surf, (cx - r * 5 // 2, cy_draw - r * 5 // 2))
    # Bright outline
    hi = tuple(min(255, c + 80) for c in color)
    pygame.draw.circle(surface, hi, (cx, cy - 2), r, 1)


class Ghost:
    def __init__(self, x: float, y: float, color: tuple[int, int, int] = (160, 220, 255)):
        self.rect = pygame.Rect(0, 0, 18, 18)
        self.rect.center = (int(x), int(y))
        self.color = color
        self.speed = 54.0
        self.visible = True
        self.timer = random.uniform(MONSTER_LIFESPAN_MIN, MONSTER_LIFESPAN_MAX)
        # Behavior state (set by ghost index / color)
        #   "chaser"   — Red:   direct pursuit, charge-telegraphs
        #   "lurker"   — Green: dormant until player close, then ambush
        #   "patterner"— Blue:  patrol a fixed path
        self.behavior = "chaser"
        self.charging = False
        self.charge_timer = 0.0         # countdown to charge
        self.dormant = False            # lurker is dormant until proximity
        self.patrol_pts: list[tuple] = []
        self.patrol_idx = 0
        self.patrol_timer = 0.0
        self.origin = (int(x), int(y))  # spawn point for patrol

    def set_behavior(self, behavior: str):
        """Call after init to configure ghost AI type."""
        self.behavior = behavior
        if behavior == "lurker":
            self.dormant = True
        elif behavior == "patterner":
            ox, oy = self.origin
            spread = 60
            self.patrol_pts = [
                (ox - spread, oy), (ox, oy - spread),
                (ox + spread, oy), (ox, oy + spread),
            ]

    def update(self, dt: float, target_pos: pygame.math.Vector2, walls: list[pygame.Rect]):
        if not self.visible:
            return

        dist = pygame.math.Vector2(self.rect.center).distance_to(target_pos)
        direction = target_pos - pygame.math.Vector2(self.rect.center)
        if direction.length_squared() > 0.5:
            direction = direction.normalize()

        if self.behavior == "chaser":
            # Telegraph a charge when within 130 px, then burst
            if dist < 130 and not self.charging:
                self.charging = True
                self.charge_timer = 0.45   # 0.45s wind-up before burst
            if self.charging:
                self.charge_timer -= dt
                if self.charge_timer <= 0:
                    self.charging = False
                    burst = direction * self.speed * 2.5 * dt
                    self._move_with_collisions(burst.x, burst.y, walls)
                    return
            move = direction * self.speed * dt
            self._move_with_collisions(move.x, move.y, walls)

        elif self.behavior == "lurker":
            if self.dormant:
                if dist < 110:  # wake up
                    self.dormant = False
                    self.speed = 72.0   # surge forward when awake
                return
            # Awake: rush player
            move = direction * self.speed * dt
            self._move_with_collisions(move.x, move.y, walls)

        elif self.behavior == "patterner":
            if not self.patrol_pts:
                return
            tgt = pygame.math.Vector2(self.patrol_pts[self.patrol_idx])
            to_pt = tgt - pygame.math.Vector2(self.rect.center)
            if to_pt.length() < 6:
                self.patrol_idx = (self.patrol_idx + 1) % len(self.patrol_pts)
            else:
                d = to_pt.normalize()
                self._move_with_collisions(d.x * self.speed * dt, d.y * self.speed * dt, walls)

        else:  # default
            move = direction * self.speed * dt
            self._move_with_collisions(move.x, move.y, walls)

    def update_visibility(self, dt: float):
        self.timer -= dt
        if self.timer > 0:
            return
        if self.visible:
            self.visible = False
            self.timer = 1.0
            self.dormant = (self.behavior == "lurker")  # lurker resets to dormant on reappear
        else:
            self.visible = True
            self.timer = random.uniform(MONSTER_LIFESPAN_MIN, MONSTER_LIFESPAN_MAX)

    def _move_with_collisions(self, dx: float, dy: float, walls: list[pygame.Rect]):
        new_rect = self.rect.move(dx, 0)
        if not any(new_rect.colliderect(w) for w in walls):
            self.rect = new_rect
        new_rect = self.rect.move(0, dy)
        if not any(new_rect.colliderect(w) for w in walls):
            self.rect = new_rect

    def draw(self, surface: pygame.Surface):
        if not self.visible:
            return
        cx, cy = self.rect.center
        _draw_ghost_shape(surface, cx, cy, self.rect.width // 2, self.color,
                          charging=self.charging, dormant=self.dormant)


# -----------------------------
# NPC Bobby - Detailed Human Character
# -----------------------------
class NPC:
    def __init__(self, x: float, y: float):
        self.name = "Bobby"
        self.rect = pygame.Rect(0, 0, 32, 40)
        self.rect.center = (int(x), int(y))
        self.facing = pygame.math.Vector2(0, -1)  # Facing up initially
        
        # Movement and behavior
        self.speed = 60.0
        self.state = "idle"  # idle, walking, talking, waving
        self.state_timer = random.uniform(2.0, 4.0)
        self.patrol_waypoints = [
            (WIDTH * 0.25, HEIGHT * 0.5),
            (WIDTH * 0.5, HEIGHT * 0.25),
            (WIDTH * 0.75, HEIGHT * 0.5),
            (WIDTH * 0.5, HEIGHT * 0.75),
        ]
        self.current_waypoint = 0
        
        # Dialogue and interaction
        self.dialogue_messages = [
            "Stay alert!",
            "Hide when danger appears!",
            "Use items to survive longer!",
            "The monsters are getting closer!",
            "You've got this!",
            "Watch your surroundings!",
            "Good luck out there!",
        ]
        self.dialogue_index = 0
        self.current_dialogue = ""
        self.dialogue_timer = 0.0
        self.showing_dialogue = False
        
        # Appearance and animation
        self.animation_timer = 0.0
        self.animation_bounce = 0.0
        self.shirt_color = (80, 140, 200)  # Blue shirt
        self.pants_color = (50, 50, 60)    # Dark grey pants
        self.skin_color = (230, 180, 140)  # Skin tone
        self.hair_color = (80, 60, 40)     # Brown hair
        
        # Interaction
        self.player_proximity_timer = 0.0
        self.last_interaction_time = 0.0
        self.min_interaction_cooldown = 5.0

    def set_target_waypoint(self, index: int):
        """Set target patrol waypoint."""
        self.current_waypoint = index % len(self.patrol_waypoints)

    def get_random_dialogue(self) -> str:
        """Get a random dialogue message."""
        message = self.dialogue_messages[self.dialogue_index]
        self.dialogue_index = (self.dialogue_index + 1) % len(self.dialogue_messages)
        return message

    def update(self, dt: float, player_rect: pygame.Rect):
        """Update NPC behavior based on time and player proximity."""
        self.animation_timer += dt
        
        # Calculate distance to player
        player_center = pygame.math.Vector2(player_rect.center)
        npc_center = pygame.math.Vector2(self.rect.center)
        player_distance = player_center.distance_to(npc_center)
        
        # Update dialogue timer
        if self.showing_dialogue:
            self.dialogue_timer -= dt
            if self.dialogue_timer <= 0:
                self.showing_dialogue = False
        
        # Handle proximity-based reactions
        if player_distance < 150 and not self.showing_dialogue:
            self.player_proximity_timer -= dt
            if self.player_proximity_timer <= 0 and (self.last_interaction_time == 0 or dt > self.min_interaction_cooldown):
                # React to player proximity
                self.showing_dialogue = True
                self.current_dialogue = self.get_random_dialogue()
                self.dialogue_timer = 3.0
                self.state = "talking"
                self.state_timer = 3.0
                self.last_interaction_time = 0
                # Face towards player
                direction = player_center - npc_center
                if direction.length_squared() > 0:
                    self.facing = direction.normalize()
                self.player_proximity_timer = 4.0
        else:
            self.player_proximity_timer = 2.0
        
        # Update last interaction time
        if self.last_interaction_time >= 0:
            self.last_interaction_time += dt
            if self.last_interaction_time > self.min_interaction_cooldown:
                self.last_interaction_time = 0
        
        # State machine
        self.state_timer -= dt
        
        if self.state == "idle":
            if self.state_timer <= 0:
                # Transition to walking
                self.state = "walking"
                self.state_timer = random.uniform(3.0, 6.0)
                self.set_target_waypoint(random.randint(0, len(self.patrol_waypoints) - 1))
                
        elif self.state == "walking":
            # Move towards waypoint
            target_x, target_y = self.patrol_waypoints[self.current_waypoint]
            target = pygame.math.Vector2(target_x, target_y)
            direction = target - npc_center
            
            if direction.length_squared() > 100:
                direction = direction.normalize()
                self.facing = direction
                self.rect.x += direction.x * self.speed * dt
                self.rect.y += direction.y * self.speed * dt
                
                # Bounds checking
                self.rect.left = max(0, self.rect.left)
                self.rect.right = min(WIDTH, self.rect.right)
                self.rect.top = max(0, self.rect.top)
                self.rect.bottom = min(HEIGHT, self.rect.bottom)
            else:
                # Reached waypoint, transition to idle
                self.state = "idle"
                self.state_timer = random.uniform(2.0, 4.0)
                self.current_waypoint = (self.current_waypoint + 1) % len(self.patrol_waypoints)
                
        elif self.state == "talking":
            # Just stand and face player
            if self.state_timer <= 0:
                # Return to patrol
                self.state = "idle"
                self.state_timer = random.uniform(2.0, 4.0)
        
        # Gentle bounce animation
        self.animation_bounce = math.sin(self.animation_timer * 2.0) * 2

    def draw(self, surface: pygame.Surface):
        """Draw NPC as a detailed human character."""
        # Position with animation bounce
        bounce_y = self.animation_bounce if self.state == "idle" or self.state == "talking" else self.animation_bounce * 0.5
        draw_x = self.rect.centerx
        draw_y = self.rect.centery + bounce_y
        
        # Draw shadow
        shadow = pygame.Surface((self.rect.width * 1.2, 6), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 80), shadow.get_rect())
        shadow_rect = shadow.get_rect(center=(draw_x, self.rect.centery + 18))
        surface.blit(shadow, shadow_rect)
        
        # Draw body parts
        # Legs
        leg_width = 8
        leg_height = 14
        left_leg_x = draw_x - 6
        right_leg_x = draw_x + 6
        leg_y = draw_y + 8
        pygame.draw.rect(surface, self.pants_color, pygame.Rect(left_leg_x - leg_width // 2, leg_y, leg_width, leg_height))
        pygame.draw.rect(surface, self.pants_color, pygame.Rect(right_leg_x - leg_width // 2, leg_y, leg_width, leg_height))
        
        # Body (torso)
        torso_rect = pygame.Rect(draw_x - 10, draw_y - 8, 20, 18)
        pygame.draw.rect(surface, self.shirt_color, torso_rect, border_radius=3)
        
        # Arms
        arm_width = 4
        arm_height = 12
        # Left arm
        pygame.draw.rect(surface, self.skin_color, pygame.Rect(draw_x - 12, draw_y - 4, arm_width, arm_height))
        # Right arm
        pygame.draw.rect(surface, self.skin_color, pygame.Rect(draw_x + 8, draw_y - 4, arm_width, arm_height))
        
        # Head
        head_y = draw_y - 16
        pygame.draw.circle(surface, self.skin_color, (int(draw_x), int(head_y)), 7)
        
        # Hair
        pygame.draw.circle(surface, self.hair_color, (int(draw_x), int(head_y - 3)), 8)
        
        # Face features
        eye_offset = 3
        pygame.draw.circle(surface, (50, 50, 50), (int(draw_x - eye_offset), int(head_y - 1)), 1)
        pygame.draw.circle(surface, (50, 50, 50), (int(draw_x + eye_offset), int(head_y - 1)), 1)
        
        # Simple smile
        if self.state == "talking" or self.showing_dialogue:
            pygame.draw.line(surface, (50, 50, 50), (draw_x - 2, head_y + 2), (draw_x + 2, head_y + 2), 1)
        
        # Direction indicator (where Bobby is facing)
        end_x = draw_x + self.facing.x * 12
        end_y = draw_y + self.facing.y * 12
        pygame.draw.line(surface, (255, 200, 100), (draw_x, draw_y), (int(end_x), int(end_y)), 2)
        
        # Draw dialogue bubble if showing
        if self.showing_dialogue:
            dialogue_text = self.current_dialogue
            bubble_width = min(120, len(dialogue_text) * 5 + 10)
            bubble_height = 30
            bubble_x = int(draw_x - bubble_width // 2)
            bubble_y = int(head_y - 30)
            
            # Dialogue bubble background
            pygame.draw.rect(surface, (255, 255, 200), pygame.Rect(bubble_x, bubble_y, bubble_width, bubble_height), border_radius=4)
            pygame.draw.rect(surface, (100, 100, 50), pygame.Rect(bubble_x, bubble_y, bubble_width, bubble_height), 2, border_radius=4)
            
            # Dialogue Q    Q=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90=90bubble tail
            tail_points = [(int(draw_x - 3), int(head_y - 5)), (int(draw_x + 3), int(head_y - 5)), (int(draw_x), int(head_y))]
            pygame.draw.polygon(surface, (255, 255, 200), tail_points)
            
            # Text (simplified - just show "Bobby says...")
            font = pygame.font.SysFont("consolas", 10)
            text_surface = font.render(self.name + " says:", True, (50, 50, 50))
            surface.blit(text_surface, (bubble_x + 5, bubble_y + 4))
        
        # Status indicator
        state_color = (100, 200, 100) if self.state == "idle" else (100, 150, 255)
        pygame.draw.circle(surface, state_color, (int(draw_x + 11), int(draw_y - 16)), 3)


# -----------------------------
# Game
# -----------------------------
class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Oh My Goodness")
        self.fullscreen = False
        self.base_size = (WIDTH, HEIGHT)
        self.screen = pygame.display.set_mode(self.base_size)
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas", 20)
        self.title_font = pygame.font.SysFont("consolas", 64, bold=True)
        self.alt_font = pygame.font.SysFont("consolas", 18)

        self.commands = CommandState()
        self.player = Player(WIDTH // 2, HEIGHT // 2)
        self.monster = Monster(self.player)
        self.npc = NPC(WIDTH * 0.5, HEIGHT * 0.3)  # Bobby NPC

        self.monster_timer = self.monster.lifespan
        self.monster_present = True
        self.monster_respawn_timer = 0.0

        self.item_pickups: list[ItemPickup] = []
        self.obstacles: list[Obstacle] = []
        self.item_timer = random.uniform(ITEM_SPAWN_MIN, ITEM_SPAWN_MAX)
        self.obstacle_timer = random.uniform(OBSTACLE_SPAWN_MIN, OBSTACLE_SPAWN_MAX)

        self.current_item: Optional[str] = None
        self.freeze_timer = 0.0
        self.freeze_cooldown_timer = 0.0

        self.running = True
        self.game_over = False
        self.survival_time = 0.0
        self.score = 0
        self.best_score = 0
        self.state = GameState.HOME
        self.intro_particles: list[dict] = []
        self.intro_anim_time = 0.0
        self.last_dt = 0.0
        self.countdown_last_index = -1

        self.particles: list[Particle] = []
        self.last_voice_phrase: str = ""
        self.voice_active: bool = False
        self.voice_available: bool = False
        self.voice_error: str = ""
        self.voice_simple_mode: bool = False
        self.voice_simple_timer: float = 0.0
        self.autopilot_target: Optional[pygame.math.Vector2] = None
        self.autopilot_mode: Optional[str] = None
        self.autopilot_stop_radius: float = 10.0
        self.voice_level_ema = 0.0
        self.current_level = "arena"
        self.dungeon_tileset: Optional[pygame.Surface] = None
        self.dungeon_floor_tile: Optional[pygame.Surface] = None
        self.dungeon_wall_tile: Optional[pygame.Surface] = None
        self.dungeon_layout = DUNGEON_LAYOUT
        self.dungeon_walls: list[pygame.Rect] = []
        self.dungeon_ghosts: list[Ghost] = []
        self.arena_ghosts: list[Ghost] = []
        self.dungeon_offset = pygame.math.Vector2(0, 0)
        self.tmx_data: Optional[pytmx.TiledMap] = None
        self.tmx_wall_rects: list[pygame.Rect] = []
        self.tmx_ghosts: list[Ghost] = []
        self.camera_x = 0.0
        self.camera_y = 0.0
        self.player_hitbox = pygame.Rect(0, 0, PLAYER_HITBOX_SIZE, PLAYER_HITBOX_SIZE)
        self.tmx_scaled_tiles: dict[int, pygame.Surface] = {}

        # Screen shake
        self.shake_timer: float = 0.0
        self.shake_intensity: float = 0.0
        # Persistent progression
        self.coins_total: int = 0
        self.floor_depth: int = 0

        # World map level state
        self.world_ghosts: list[Ghost] = []
        self.world_cam_y: float = 0.0
        self.world_zone_msg: str = ""
        self.world_zone_msg_timer: float = 0.0
        self.world_last_zone_id: Optional[str] = None
        self.world_tree_detail: list[tuple] = []   # pre-baked tree circles
        self.world_icons: dict[str, pygame.Surface] = {}  # region_id → scaled icon

        self.player_img: Optional[pygame.Surface] = None
        self.monster_imgs: dict[str, pygame.Surface] = {}
        self.item_imgs: dict[str, pygame.Surface] = {}
        self.obstacle_imgs: dict[str, pygame.Surface] = {}
        self.load_assets()
        self.load_dungeon_tileset()
        self.load_tmx_map()

        self.run_manager = RunManager(LEVEL_DURATION_SECONDS, COUNTDOWN_STEP_SECONDS)
        self.audio = AudioManager(volume=SOUND_VOLUME, music_volume=MUSIC_VOLUME)

        self.voice_manager = VoiceInputManager(
            simulate_lag_seconds=VOICE_SIMULATE_LAG_SECONDS,
            command_interval_seconds=VOICE_COMMAND_INTERVAL_SECONDS,
        )
        self.voice_available = self.voice_manager.is_available
        self.voice_error = self.voice_manager.error_message
        if self.voice_available:
            self.voice_active = self.voice_manager.start()
            self.voice_error = self.voice_manager.error_message

        self.home_buttons = self.build_home_buttons()
        self.home_focus_index = 0
        self.set_focus(self.home_buttons, self.home_focus_index)
        self.pause_buttons = self.build_pause_buttons()
        self.pause_focus_index = 0
        self.set_focus(self.pause_buttons, self.pause_focus_index)
        self.level_buttons = self.build_level_buttons()
        self.level_focus_index = 0
        self.set_focus(self.level_buttons, self.level_focus_index)
        self.settings_buttons = self.build_settings_buttons()
        self.settings_focus_index = 0
        self.set_focus(self.settings_buttons, self.settings_focus_index)
        self.update_music_button_label()

        self.audio.play_music("menu")

    def apply_display_mode(self):
        flags = pygame.FULLSCREEN if self.fullscreen else 0
        self.screen = pygame.display.set_mode(self.base_size, flags)

    def toggle_voice(self):
        """Toggle mic listening if available."""
        if not self.voice_available:
            self.voice_manager = VoiceInputManager(
                simulate_lag_seconds=VOICE_SIMULATE_LAG_SECONDS,
                command_interval_seconds=VOICE_COMMAND_INTERVAL_SECONDS,
            )
            self.voice_available = self.voice_manager.is_available
            self.voice_error = self.voice_manager.error_message
            if not self.voice_available:
                return
        if self.voice_active:
            self.voice_manager.stop()
            self.voice_active = False
        else:
            self.voice_active = self.voice_manager.start()
            self.voice_error = self.voice_manager.error_message
        if not self.voice_active:
            self.clear_autopilot()

    def build_home_buttons(self) -> list[Button]:
        center_x = WIDTH // 2
        base_y = HEIGHT // 2 + 10
        return [
            Button(pygame.Rect(center_x - 140, base_y,        280, 50), "PLAY",      self.font, (40, 50, 70), (60, 80, 110)),
            Button(pygame.Rect(center_x - 140, base_y + 60,   280, 50), "DUNGEON",   self.font, (40, 50, 70), (60, 80, 110)),
            Button(pygame.Rect(center_x - 140, base_y + 120,  280, 50), "TMX MAP",   self.font, (40, 50, 70), (60, 80, 110)),
            Button(pygame.Rect(center_x - 140, base_y + 180,  280, 50), "WORLD MAP", self.font, (50, 40, 20), (90, 70, 30)),
            Button(pygame.Rect(center_x - 140, base_y + 240,  280, 50), "SETTINGS",  self.font, (40, 50, 70), (60, 80, 110)),
        ]

    def build_pause_buttons(self) -> list[Button]:
        center_x = WIDTH // 2
        base_y = HEIGHT // 2 + 10
        return [
            Button(pygame.Rect(center_x - 140, base_y, 280, 52), "RESUME", self.font, (40, 50, 70), (60, 80, 110)),
            Button(pygame.Rect(center_x - 140, base_y + 70, 280, 52), "RETURN HOME", self.font, (40, 50, 70), (60, 80, 110)),
        ]

    def build_level_buttons(self) -> list[Button]:
        center_x = WIDTH // 2
        base_y = HEIGHT // 2 + 60
        return [
            Button(pygame.Rect(center_x - 160, base_y, 320, 56), "NEW GAME", self.font, (40, 50, 70), (60, 80, 110)),
            Button(pygame.Rect(center_x - 160, base_y + 72, 320, 56), "RETURN HOME", self.font, (40, 50, 70), (60, 80, 110)),
        ]

    def build_settings_buttons(self) -> list[Button]:
        center_x = WIDTH // 2
        base_y = HEIGHT // 2 + 40
        return [
            Button(pygame.Rect(center_x - 170, base_y, 160, 50), "VOLUME -", self.font, (40, 50, 70), (60, 80, 110)),
            Button(pygame.Rect(center_x + 10, base_y, 160, 50), "VOLUME +", self.font, (40, 50, 70), (60, 80, 110)),
            Button(pygame.Rect(center_x - 120, base_y + 80, 240, 52), "MUSIC: ON", self.font, (40, 50, 70), (60, 80, 110)),
            Button(pygame.Rect(center_x - 120, base_y + 150, 240, 52), "BACK", self.font, (40, 50, 70), (60, 80, 110)),
        ]

    def load_dungeon_tileset(self):
        try:
            tileset = pygame.image.load(DUNGEON_TILESET_PATH).convert_alpha()
            self.dungeon_tileset = tileset
            floor_col, floor_row = DUNGEON_FLOOR_TILE
            wall_col, wall_row = DUNGEON_WALL_TILE
            self.dungeon_floor_tile = self.get_tile_from_tileset(tileset, floor_col, floor_row)
            self.dungeon_wall_tile = self.get_tile_from_tileset(tileset, wall_col, wall_row)
        except Exception:
            self.dungeon_tileset = None
            self.dungeon_floor_tile = None
            self.dungeon_wall_tile = None

    def get_tile_from_tileset(self, tileset: pygame.Surface, col: int, row: int) -> pygame.Surface:
        rect = pygame.Rect(col * SOURCE_TILE_SIZE, row * SOURCE_TILE_SIZE, SOURCE_TILE_SIZE, SOURCE_TILE_SIZE)
        tile = pygame.Surface((SOURCE_TILE_SIZE, SOURCE_TILE_SIZE), pygame.SRCALPHA)
        tile.blit(tileset, (0, 0), rect)
        return tile

    def build_dungeon_level(self):
        self.dungeon_walls = []
        self.dungeon_ghosts = []
        width = len(self.dungeon_layout[0])
        height = len(self.dungeon_layout)
        offset_x = (WIDTH - width * DRAW_TILE_SIZE) // 2
        offset_y = (HEIGHT - height * DRAW_TILE_SIZE) // 2
        self.dungeon_offset = pygame.math.Vector2(offset_x, offset_y)
        for y, row in enumerate(self.dungeon_layout):
            for x, cell in enumerate(row):
                world_x = offset_x + x * DRAW_TILE_SIZE
                world_y = offset_y + y * DRAW_TILE_SIZE
                rect = pygame.Rect(world_x, world_y, DRAW_TILE_SIZE, DRAW_TILE_SIZE)
                if cell == "#":
                    self.dungeon_walls.append(rect)
                elif cell == "B":
                    self.player.rect.center = rect.center
                elif cell == "G":
                    idx = len(self.dungeon_ghosts)
                    color = GHOST_COLORS[idx % len(GHOST_COLORS)]
                    g = Ghost(rect.centerx, rect.centery, color)
                    behaviors = ["chaser", "lurker", "patterner"]
                    g.set_behavior(behaviors[idx % len(behaviors)])
                    self.dungeon_ghosts.append(g)

    def load_tmx_map(self):
        try:
            self.tmx_data = pytmx.load_pygame(TMX_MAP_PATH)
        except Exception:
            self.tmx_data = None

    def build_tmx_level(self):
        self.tmx_wall_rects = []
        self.tmx_ghosts = []
        self.tmx_scaled_tiles = {}
        if not self.tmx_data:
            return

        tile_w = self.tmx_data.tilewidth
        tile_h = self.tmx_data.tileheight

        for layer in self.tmx_data.layers:
            if isinstance(layer, pytmx.TiledObjectGroup):
                lname = (layer.name or "").lower()
                for obj in layer:
                    oname = (obj.name or "").lower()
                    otype = (obj.type or "").lower()
                    if lname in ("collisions", "collision", "walls"):
                        self.tmx_wall_rects.append(pygame.Rect(obj.x, obj.y, obj.width, obj.height))
                    if oname in ("player", "bobby", "spawn") or otype in ("player", "bobby", "spawn"):
                        self.player.rect.center = (int(obj.x + obj.width / 2), int(obj.y + obj.height / 2))
                    if oname in ("ghost", "enemy") or otype in ("ghost", "enemy"):
                        color = GHOST_COLORS[len(self.tmx_ghosts) % len(GHOST_COLORS)]
                        self.tmx_ghosts.append(Ghost(obj.x + obj.width / 2, obj.y + obj.height / 2, color))

        if not self.tmx_wall_rects:
            for layer in self.tmx_data.visible_layers:
                if isinstance(layer, pytmx.TiledTileLayer):
                    lname = (layer.name or "").lower()
                    for x, y, gid in layer:
                        if gid == 0:
                            continue
                        props = self.tmx_data.get_tile_properties_by_gid(gid) or {}
                        if props.get("collide") or props.get("solid") or props.get("blocked") or lname in ("walls", "collision"):
                            self.tmx_wall_rects.append(
                                pygame.Rect(x * tile_w, y * tile_h, tile_w, tile_h)
                            )

    def set_focus(self, buttons: list[Button], index: int):
        for i, button in enumerate(buttons):
            button.focused = i == index

    def update_button_hover(self, buttons: list[Button], pos: tuple[int, int]):
        for button in buttons:
            was = button.hovered
            button.hovered = button.contains(pos)
            if button.hovered and not was:
                self.audio.play("ui_hover")

    def load_image(self, path: str, size: Optional[tuple[int, int]] = None) -> Optional[pygame.Surface]:
        try:
            img = pygame.image.load(path).convert_alpha()
            if size:
                img = pygame.transform.smoothscale(img, size)
            return img
        except Exception:
            return None

    def make_placeholder(self, size: tuple[int, int], color: tuple[int, int, int]) -> pygame.Surface:
        surf = pygame.Surface(size, pygame.SRCALPHA)
        pygame.draw.rect(surf, color, surf.get_rect(), border_radius=6)
        pygame.draw.rect(surf, (255, 255, 255, 80), surf.get_rect(), 2, border_radius=6)
        return surf

    def make_item_image(self, kind: str, size: tuple[int, int]) -> pygame.Surface:
        w, h = size
        surf = pygame.Surface(size, pygame.SRCALPHA)
        if kind == "sword":
            # Blade
            pygame.draw.polygon(surf, (200, 210, 225), [(w//2, 0), (w//2 - 2, h - 6), (w//2 + 2, h - 6)])
            pygame.draw.line(surf, (230, 235, 245), (w//2 - 1, 1), (w//2 - 1, h - 7), 1)
            # Guard
            pygame.draw.rect(surf, (180, 145, 50), (w//2 - 5, h - 6, 10, 3), border_radius=1)
            # Handle
            pygame.draw.rect(surf, (110, 65, 25), (w//2 - 2, h - 3, 4, 4), border_radius=1)
        elif kind == "smoke":
            for cx, cy, r, a in [(9, 13, 5, 180), (13, 11, 4, 160), (5, 11, 4, 160),
                                  (9,  8, 5, 200), (12,  7, 3, 170), (6,  7, 3, 170)]:
                c = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
                pygame.draw.circle(c, (195, 195, 210, a), (r, r), r)
                surf.blit(c, (cx - r, cy - r))
        elif kind == "monster_food":
            # Drumstick
            pygame.draw.ellipse(surf, (165, 82, 35), (1, 2, 13, 9))
            pygame.draw.ellipse(surf, (195, 115, 65), (2, 2, 11, 7))
            pygame.draw.rect(surf, (195, 165, 135), (7, 9, 4, 6))
            pygame.draw.circle(surf, (220, 200, 175), (9, 16), 3)
            pygame.draw.circle(surf, (240, 220, 195), (9, 15), 1)
        elif kind == "armor":
            pts = [(w//2, 1), (w - 2, 4), (w - 2, h//2 + 2), (w//2, h - 1), (2, h//2 + 2), (2, 4)]
            pygame.draw.polygon(surf, (130, 145, 165), pts)
            pygame.draw.polygon(surf, (180, 195, 215), pts, 2)
            # Shine band
            pygame.draw.line(surf, (210, 220, 235), (w//2 - 3, 5), (w//2 + 2, 5), 2)
            # Cross
            pygame.draw.rect(surf, (200, 210, 230), (w//2 - 1, 5, 2, 8))
            pygame.draw.rect(surf, (200, 210, 230), (w//2 - 3, 8, 6, 2))
        return surf

    def make_obstacle_image(self, kind: str, size: tuple[int, int]) -> pygame.Surface:
        w, h = size
        surf = pygame.Surface(size, pygame.SRCALPHA)
        if kind == "bush":
            # Ground shadow
            sh = pygame.Surface((w, 10), pygame.SRCALPHA)
            pygame.draw.ellipse(sh, (0, 0, 0, 55), sh.get_rect())
            surf.blit(sh, (0, h - 10))
            # Dark inner base
            pygame.draw.circle(surf, (20, 75, 20), (w // 2, h // 2 + 5), w // 3)
            # Main foliage clusters
            for cx, cy, r, col in [
                (w // 2,      h // 2 + 2, w // 3,      (42, 120, 38)),
                (w // 3,      h // 2 + 4, w // 4 + 1,  (38, 112, 34)),
                (2 * w // 3,  h // 2 + 4, w // 4 + 1,  (46, 125, 40)),
                (w // 2,      h // 3,     w // 4,       (55, 140, 45)),
                (w // 3 - 2,  h // 3 + 2, w // 5,      (50, 132, 42)),
                (2*w//3 + 2,  h // 3 + 2, w // 5,      (52, 135, 43)),
            ]:
                pygame.draw.circle(surf, col, (cx, cy), r)
            # Highlight clusters (top-left light)
            for cx, cy, r, col in [
                (w // 2 - 4,  h // 3 - 3, w // 7,      (95, 175, 65)),
                (w // 3,      h // 3 - 1, w // 8,      (88, 168, 60)),
                (2*w // 3,    h // 3 - 1, w // 8,      (92, 172, 63)),
                (w // 2,      h // 4,     w // 9,      (110, 190, 75)),
            ]:
                pygame.draw.circle(surf, col, (cx, cy), r)
        elif kind == "box":
            # Wooden crate
            pygame.draw.rect(surf, (145, 100, 55), (2, 2, w - 4, h - 4), border_radius=3)
            pygame.draw.line(surf, (100, 68, 30), (2, h // 3),     (w - 2, h // 3),     2)
            pygame.draw.line(surf, (100, 68, 30), (2, 2 * h // 3), (w - 2, 2 * h // 3), 2)
            pygame.draw.line(surf, (100, 68, 30), (w // 3, 2),     (w // 3, h - 2),     2)
            pygame.draw.line(surf, (100, 68, 30), (2*w//3, 2),     (2*w//3, h - 2),     2)
            for cx, cy in [(5, 5), (w - 5, 5), (5, h - 5), (w - 5, h - 5)]:
                pygame.draw.circle(surf, (75, 55, 25), (cx, cy), 2)
            pygame.draw.rect(surf, (80, 55, 25), (2, 2, w - 4, h - 4), 2, border_radius=3)
        return surf

    def load_assets(self):
        self.player_img = self.load_image(PLAYER_ASSET, (self.player.size, self.player.size))
        for key, path in MONSTER_ASSETS.items():
            img = self.load_image(path, (28, 28))
            if img:
                self.monster_imgs[key] = img
        for key, path in ITEM_ASSETS.items():
            self.item_imgs[key] = self.load_image(path, (18, 18)) or self.make_item_image(key, (18, 18))
        for key, path in OBSTACLE_ASSETS.items():
            size = (48, 48)
            self.obstacle_imgs[key] = self.load_image(path, size) or self.make_obstacle_image(key, size)
        self._load_world_icons()

    def _load_world_icons(self):
        """Load game-icons.net icons for each world-map region and cache them."""
        icon_dir = os.path.join(ASSET_DIR, "world_icons")
        ICON_SIZE = (28, 28)

        # Map region_id → icon filename (fallback to None = no icon)
        region_icons = {
            "forest_nw":           "forest.png",
            "forest_ne1":          "forest.png",
            "forest_ne2":          "forest.png",
            "forest_w1":           "forest.png",
            "forest_w2":           "forest.png",
            "road_main":           None,
            "path_forest_gate":    None,
            "room_guard_barracks": "barracks.png",
            "room_east_guardpost": "barracks.png",
            "room_supply_cache":   "chest.png",
            "room_lookout_post":   "tower.png",
            "room_armory":         "sword.png",
            "room_throne_hall":    "castle.png",
            "room_inner_court":    "castle.png",
            "room_archive":        "skull.png",   # skull as archive fallback
            "room_sea_watch":      "sea.png",
            "room_chapel":         "chapel.png",
            "room_treasury":       "chest.png",
            "room_dungeon_east":   "dungeon.png",
            "room_cellar":         "dungeon.png",
            "room_storage":        "chest.png",
            "room_crypt":          "skull.png",
            "room_bone_chamber":   "skull.png",
            "room_deep_vault":     "key.png",
            "room_burial_chamber": "grave.png",
            "room_ghost_hollow":   "ghost.png",
            "room_dark_passage":   "dungeon.png",
            "room_final_rest":     "grave.png",
            "tower_watchtower":    "tower.png",
            "water_grimshore":     "sea.png",
        }

        self.world_icons = {}
        for region_id, fname in region_icons.items():
            if fname is None:
                continue
            path = os.path.join(icon_dir, fname)
            img = self.load_image(path, ICON_SIZE)
            if img:
                # Tint white icon to a warm gold colour for readability on dark terrain
                tinted = img.copy()
                tinted.fill((255, 220, 100, 0), special_flags=pygame.BLEND_RGBA_MAX)
                self.world_icons[region_id] = tinted

    # -------- Screen shake --------
    def shake(self, intensity: float, duration: float):
        if intensity > self.shake_intensity:
            self.shake_intensity = intensity
            self.shake_timer = duration

    def _shake_offset(self) -> tuple[int, int]:
        if self.shake_timer <= 0:
            return (0, 0)
        t = self.shake_timer
        s = self.shake_intensity * min(1.0, t / 0.05)
        return (int(random.uniform(-s, s)), int(random.uniform(-s, s)))

    # -------- Autopilot helpers --------
    def clear_autopilot(self):
        self.autopilot_target = None
        self.autopilot_mode = None

    def clear_movement(self):
        self.commands.move_up = False
        self.commands.move_down = False
        self.commands.move_left = False
        self.commands.move_right = False
        self.commands.run = False

    def set_autopilot_to_point(self, x: float, y: float, mode: str):
        self.autopilot_target = pygame.math.Vector2(x, y)
        self.autopilot_mode = mode

    def find_nearest_obstacle(self, kind: str) -> Optional[Obstacle]:
        if not self.obstacles:
            return None
        ppos = pygame.math.Vector2(self.player.rect.center)
        best = None
        best_dist = float("inf")
        for obs in self.obstacles:
            if obs.kind != kind:
                continue
            dist = ppos.distance_to(obs.rect.center)
            if dist < best_dist:
                best_dist = dist
                best = obs
        return best

    def find_nearest_item(self) -> Optional[ItemPickup]:
        if not self.item_pickups:
            return None
        ppos = pygame.math.Vector2(self.player.rect.center)
        best = None
        best_dist = float("inf")
        for itm in self.item_pickups:
            dist = ppos.distance_to(itm.rect.center)
            if dist < best_dist:
                best_dist = dist
                best = itm
        return best

    def update_autopilot(self, dt: float):
        if not self.autopilot_target:
            return

        # Cancel autopilot if manual movement keys are pressed
        keys = pygame.key.get_pressed()
        if keys[pygame.K_w] or keys[pygame.K_a] or keys[pygame.K_s] or keys[pygame.K_d] or keys[pygame.K_UP] or keys[pygame.K_DOWN] or keys[pygame.K_LEFT] or keys[pygame.K_RIGHT]:
            self.clear_autopilot()
            return

        # Move toward target
        ppos = pygame.math.Vector2(self.player.rect.center)
        to_target = self.autopilot_target - ppos
        dist = to_target.length()
        if dist <= self.autopilot_stop_radius:
            # Arrived
            self.commands.move_up = self.commands.move_down = self.commands.move_left = self.commands.move_right = False
            if self.autopilot_mode and self.autopilot_mode.startswith("hide_"):
                self.commands.hide = True
            self.clear_autopilot()
            return

        # Set movement flags toward target (allow diagonal)
        self.commands.move_up = to_target.y < -1
        self.commands.move_down = to_target.y > 1
        self.commands.move_left = to_target.x < -1
        self.commands.move_right = to_target.x > 1

    # -------- Voice helpers --------
    def process_voice_commands(self):
        for phrase in self.voice_manager.poll_commands():
            handled = self.handle_voice_phrase(phrase)
            if phrase:
                self.last_voice_phrase = phrase

    def handle_voice_phrase(self, phrase: str) -> Optional[str]:
        """
        Map simple phrases to commands.
        Requires wake word first ("bobby ..."), then enters simple mode where plain "up/down/left/right"
        are accepted for a short window.
        """
        p = phrase.strip().lower()
        if not p:
            return None

        activated = False
        # Wake word unlocks simple mode (just saying "bobby" or "bobby <command>")
        if p == VOICE_WAKE_WORD:
            self.voice_simple_mode = True
            self.voice_simple_timer = 45.0
            return "Listening"
        if VOICE_WAKE_WORD in p:
            p = p.split(VOICE_WAKE_WORD, 1)[1].strip()
            self.voice_simple_mode = True
            self.voice_simple_timer = 45.0
            activated = True
        if not self.voice_simple_mode:
            return None

        handled = self.handle_command_phrase(p)
        if handled:
            # refresh window on any valid command
            self.voice_simple_mode = True
            self.voice_simple_timer = 45.0
            return handled
        # If we activated but nothing parsed, still stay in simple mode for the timer
        return "Listening" if activated else None

    def handle_command_phrase(self, p: str) -> Optional[str]:
        """Parse actual commands (no wake word here)."""
        if ("bush" in p) and any(key in p for key in ("hide", "go", "move", "to")):
            target = self.find_nearest_obstacle("bush")
            if target:
                self.set_autopilot_to_point(target.rect.centerx, target.rect.centery, "hide_bush")
                return "Hiding in bush"
            return "No bush nearby."
        if ("box" in p) and any(key in p for key in ("hide", "go", "move", "to")):
            target = self.find_nearest_obstacle("box")
            if target:
                self.set_autopilot_to_point(target.rect.centerx, target.rect.centery, "hide_box")
                return "Hiding in box"
            return "No box nearby."

        if any(k in p for k in ("pick up item", "pickup item", "get item", "grab item", "take item")):
            target = self.find_nearest_item()
            if target:
                self.set_autopilot_to_point(target.rect.centerx, target.rect.centery, "pickup_item")
                return "Getting item."
            return "No item nearby."

        dir_word = self.find_direction_in_phrase(p)
        if dir_word:
            self.set_direction(dir_word)
            return f"Moving {dir_word}."

        if "attack" in p:
            # Activate sword if held, then move toward monster if present
            if self.current_item == "sword":
                self.commands.use_item = True
            if self.player.sword_timer > 0 or self.current_item == "sword":
                if self.monster_present and self.monster:
                    self.set_autopilot_to_point(self.monster.rect.centerx, self.monster.rect.centery, "attack_monster")
                return "Attacking."
            return "No sword ready."

        if "turn" in p:
            self.commands.turn_around_requested = True
            return "Turning"

        if "freeze" in p:
            self.commands.freeze = True
            return "Freeze"

        if "use" in p or "item" in p:
            self.commands.use_item = True
            return "Using item."

        if "walk" in p or "stop" in p:
            self.commands.run = False
            return "Walking"
        if "run" in p or "sprint" in p:
            self.commands.run = True
            return "Running"

        if "hide" in p:
            self.commands.hide = True
            return "Hiding."
        if "unhide" in p or "show" in p or "stop hiding" in p:
            self.commands.hide = False
            return "No longer hiding."

        return None

    def find_direction_in_phrase(self, p: str) -> Optional[str]:
        """Return canonical direction if phrase sounds like a direction anywhere in the phrase."""
        cleaned = p.replace(",", " ").replace(".", " ")
        tokens = cleaned.split()
        candidates = set(tokens)
        candidates.add(cleaned.replace(" ", ""))
        direction_aliases = {
            "left": {"left", "leff", "lef", "lift", "l eft", "lft", "laugh", "laft", "loft", "lefts"},
            "right": {"right", "wright", "write", "rite", "rightt", "riht", "riteh", "rights"},
            "up": {"up", "upp", "app"},
            "down": {"down", "dowm", "dawn", "don", "doun"},
        }
        for cand in candidates:
            for dir_name, alias_set in direction_aliases.items():
                if cand in alias_set:
                    return dir_name
        return None

    def set_direction(self, dir_word: str):
        self.commands.move_up = self.commands.move_down = self.commands.move_left = self.commands.move_right = False
        if dir_word == "up":
            self.commands.move_up = True
        elif dir_word == "down":
            self.commands.move_down = True
        elif dir_word == "left":
            self.commands.move_left = True
        elif dir_word == "right":
            self.commands.move_right = True

    # -------- Helpers --------
    def spawn_item(self):
        kind = random.choice(["sword", "smoke", "monster_food", "armor"])
        size = 18
        rect = pygame.Rect(0, 0, size, size)
        rect.center = (random.randint(40, WIDTH - 40), random.randint(40, HEIGHT - 40))
        self.item_pickups.append(ItemPickup(kind=kind, rect=rect, ttl=ITEM_LIFETIME))

    def spawn_obstacle(self):
        kind = random.choice(["bush", "box"])
        size = random.randint(36, 52)
        rect = pygame.Rect(0, 0, size, size)
        rect.center = (random.randint(60, WIDTH - 60), random.randint(60, HEIGHT - 60))
        ttl = random.uniform(OBSTACLE_LIFETIME_MIN, OBSTACLE_LIFETIME_MAX)
        self.obstacles.append(Obstacle(kind=kind, rect=rect, ttl=ttl))

    def spawn_monster(self):
        self.monster = Monster(self.player)
        self.monster_timer = self.monster.lifespan
        self.monster_present = True

    def spawn_arena_ghosts(self, count: int = 1):
        """Spawn ghosts for the arena level at random positions."""
        self.arena_ghosts = []
        # Spawn only red ghost
        x = random.uniform(100, WIDTH - 100)
        y = random.uniform(100, HEIGHT - 100)
        red_color = GHOST_COLORS[0]  # Red
        self.arena_ghosts.append(Ghost(x, y, red_color))

    # -------- Event Handling / Commands --------
    def handle_events(self):
        self.commands.turn_around_requested = False
        self.commands.use_item = False
        self.commands.freeze = False

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif hasattr(pygame, "WINDOWFOCUSLOST") and event.type == pygame.WINDOWFOCUSLOST:
                if self.state == GameState.PLAYING:
                    self.state = GameState.PAUSED
                    self.clear_movement()
                    self.pause_focus_index = 0
                    self.set_focus(self.pause_buttons, self.pause_focus_index)
            elif event.type == pygame.ACTIVEEVENT and getattr(event, "gain", 1) == 0:
                if self.state == GameState.PLAYING:
                    self.state = GameState.PAUSED
                    self.clear_movement()
                    self.pause_focus_index = 0
                    self.set_focus(self.pause_buttons, self.pause_focus_index)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    self.fullscreen = not self.fullscreen
                    self.apply_display_mode()
                if event.key == pygame.K_v:
                    self.toggle_voice()
                if self.state == GameState.HOME:
                    self.handle_home_keydown(event)
                elif self.state == GameState.PLAYING:
                    self.handle_playing_keydown(event)
                elif self.state == GameState.PAUSED:
                    self.handle_pause_keydown(event)
                elif self.state == GameState.LEVEL_COMPLETE:
                    self.handle_level_keydown(event)
                elif self.state == GameState.SETTINGS:
                    self.handle_settings_keydown(event)
            elif event.type == pygame.KEYUP:
                if self.state == GameState.PLAYING:
                    self.handle_playing_keyup(event)
            elif event.type == pygame.MOUSEMOTION:
                if self.state == GameState.HOME:
                    self.update_button_hover(self.home_buttons, event.pos)
                elif self.state == GameState.PAUSED:
                    self.update_button_hover(self.pause_buttons, event.pos)
                elif self.state == GameState.LEVEL_COMPLETE:
                    self.update_button_hover(self.level_buttons, event.pos)
                elif self.state == GameState.SETTINGS:
                    self.update_button_hover(self.settings_buttons, event.pos)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.state == GameState.HOME:
                    self.handle_home_click(event.pos)
                elif self.state == GameState.PAUSED:
                    self.handle_pause_click(event.pos)
                elif self.state == GameState.LEVEL_COMPLETE:
                    self.handle_level_click(event.pos)
                elif self.state == GameState.SETTINGS:
                    self.handle_settings_click(event.pos)

    def handle_home_keydown(self, event):
        if event.key in (pygame.K_RETURN, pygame.K_SPACE):
            self.audio.play("ui_click")
            self.activate_home_button(self.home_focus_index)
        elif event.key == pygame.K_TAB:
            self.home_focus_index = (self.home_focus_index + 1) % len(self.home_buttons)
            self.set_focus(self.home_buttons, self.home_focus_index)
        elif event.key == pygame.K_ESCAPE:
            self.running = False

    def handle_playing_keydown(self, event):
        if self.game_over and event.key in (pygame.K_RETURN, pygame.K_SPACE):
            self.start_new_game(level=self.current_level)
            return
        if event.key in (pygame.K_w, pygame.K_UP):
            self.commands.move_up = True
            self.clear_autopilot()
        if event.key in (pygame.K_s, pygame.K_DOWN):
            self.commands.move_down = True
            self.clear_autopilot()
        if event.key in (pygame.K_a, pygame.K_LEFT):
            self.commands.move_left = True
            self.clear_autopilot()
        if event.key in (pygame.K_d, pygame.K_RIGHT):
            self.commands.move_right = True
            self.clear_autopilot()
        if event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
            self.commands.run = True
        if event.key == pygame.K_SPACE:
            self.commands.dash = True
        if event.key == pygame.K_h:
            self.commands.hide = not self.commands.hide
        if event.key == pygame.K_e:
            self.commands.use_item = True
        if event.key == pygame.K_r:
            self.commands.turn_around_requested = True
        if event.key == pygame.K_f:
            self.commands.freeze = True
        if event.key == pygame.K_p:
            self.state = GameState.PAUSED
            self.clear_movement()
            self.pause_focus_index = 0
            self.set_focus(self.pause_buttons, self.pause_focus_index)

    def handle_pause_keydown(self, event):
        if event.key == pygame.K_ESCAPE:
            self.state = GameState.PLAYING
        elif event.key == pygame.K_TAB:
            self.pause_focus_index = (self.pause_focus_index + 1) % len(self.pause_buttons)
            self.set_focus(self.pause_buttons, self.pause_focus_index)
        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
            self.audio.play("ui_click")
            self.activate_pause_button(self.pause_focus_index)
        elif event.key == pygame.K_p:
            self.state = GameState.PLAYING

    def handle_level_keydown(self, event):
        if event.key == pygame.K_ESCAPE:
            self.return_home()
        elif event.key == pygame.K_TAB:
            self.level_focus_index = (self.level_focus_index + 1) % len(self.level_buttons)
            self.set_focus(self.level_buttons, self.level_focus_index)
        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
            self.audio.play("ui_click")
            self.activate_level_button(self.level_focus_index)

    def handle_settings_keydown(self, event):
        if event.key == pygame.K_ESCAPE:
            self.return_home()
        elif event.key == pygame.K_TAB:
            self.settings_focus_index = (self.settings_focus_index + 1) % len(self.settings_buttons)
            self.set_focus(self.settings_buttons, self.settings_focus_index)
        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
            self.audio.play("ui_click")
            self.activate_settings_button(self.settings_focus_index)
        elif event.key == pygame.K_LEFT:
            self.adjust_music_volume(-MUSIC_VOLUME_STEP)
        elif event.key == pygame.K_RIGHT:
            self.adjust_music_volume(MUSIC_VOLUME_STEP)

    def handle_playing_keyup(self, event):
        if event.key in (pygame.K_w, pygame.K_UP):
            self.commands.move_up = False
        if event.key in (pygame.K_s, pygame.K_DOWN):
            self.commands.move_down = False
        if event.key in (pygame.K_a, pygame.K_LEFT):
            self.commands.move_left = False
        if event.key in (pygame.K_d, pygame.K_RIGHT):
            self.commands.move_right = False
        if event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
            self.commands.run = False

    def handle_home_click(self, pos: tuple[int, int]):
        for idx, button in enumerate(self.home_buttons):
            if button.contains(pos):
                self.home_focus_index = idx
                self.set_focus(self.home_buttons, idx)
                self.audio.play("ui_click")
                self.activate_home_button(idx)
                break

    def handle_pause_click(self, pos: tuple[int, int]):
        for idx, button in enumerate(self.pause_buttons):
            if button.contains(pos):
                self.pause_focus_index = idx
                self.set_focus(self.pause_buttons, idx)
                self.audio.play("ui_click")
                self.activate_pause_button(idx)
                break

    def handle_level_click(self, pos: tuple[int, int]):
        for idx, button in enumerate(self.level_buttons):
            if button.contains(pos):
                self.level_focus_index = idx
                self.set_focus(self.level_buttons, idx)
                self.audio.play("ui_click")
                self.activate_level_button(idx)
                break

    def handle_settings_click(self, pos: tuple[int, int]):
        for idx, button in enumerate(self.settings_buttons):
            if button.contains(pos):
                self.settings_focus_index = idx
                self.set_focus(self.settings_buttons, idx)
                self.audio.play("ui_click")
                self.activate_settings_button(idx)
                break

    def activate_home_button(self, index: int):
        if index == 0:
            self.start_new_game(level="arena")
        elif index == 1:
            self.start_new_game(level="dungeon")
        elif index == 2:
            self.start_new_game(level="tmx")
        elif index == 3:
            self.start_new_game(level="world")
        elif index == 4:
            self.state = GameState.SETTINGS
            self.settings_focus_index = 0
            self.set_focus(self.settings_buttons, self.settings_focus_index)
            self.update_music_button_label()

    def activate_settings_button(self, index: int):
        if index == 0:
            self.adjust_music_volume(-MUSIC_VOLUME_STEP)
        elif index == 1:
            self.adjust_music_volume(MUSIC_VOLUME_STEP)
        elif index == 2:
            self.audio.toggle_music()
            self.update_music_button_label()
        elif index == 3:
            self.return_home()

    def activate_pause_button(self, index: int):
        if index == 0:
            self.state = GameState.PLAYING
        elif index == 1:
            self.return_home()

    def activate_level_button(self, index: int):
        if index == 0:
            self.start_new_game(level="arena")
        elif index == 1:
            self.return_home()

    def adjust_music_volume(self, delta: float):
        new_volume = self.audio.music_volume + delta
        self.audio.set_music_volume(new_volume)

    def update_music_button_label(self):
        # Update the music toggle button label to reflect current state
        if len(self.settings_buttons) > 2:
            music_status = "MUSIC: ON" if self.audio.music_enabled else "MUSIC: OFF"
            self.settings_buttons[2].label = music_status

    # -------- Game State --------
    def start_new_game(self, level: str = "arena"):
        self.reset(level=level)
        self.state = GameState.PLAYING
        now = time.perf_counter()
        self.run_manager.start_countdown(now)
        self.countdown_last_index = -1
        self.audio.play_music("game")

    def return_home(self):
        self.reset(level="arena")
        self.state = GameState.HOME
        self.home_focus_index = 0
        self.set_focus(self.home_buttons, self.home_focus_index)
        self.audio.play_music("menu")

    def reset(self, level: str = "arena"):
        self.current_level = level
        self.player = Player(WIDTH // 2, HEIGHT // 2)
        self.npc = NPC(WIDTH * 0.5, HEIGHT * 0.3)  # Reset Bobby NPC
        self.monster_respawn_timer = 0.0
        self.item_pickups = []
        self.obstacles = []
        self.current_item = None
        self.freeze_timer = 0.0
        self.freeze_cooldown_timer = 0.0
        self.game_over = False
        self.survival_time = 0.0
        self.score = 0
        self.shake_timer = 0.0
        self.shake_intensity = 0.0
        self.player.health = MAX_HEALTH
        self.player.coins = 0
        self.player.iframes = 0.0
        self.player.dash_timer = 0.0
        self.player.dash_cooldown_timer = 0.0
        self.player.hurt_flash = 0.0
        self.particles = []
        self.commands = CommandState()
        self.voice_manager.clear_commands()
        self.last_voice_phrase = ""
        self.voice_simple_mode = False
        self.voice_simple_timer = 0.0
        self.clear_autopilot()
        self.run_manager.reset()

        if level == "arena":
            self.arena_ghosts = []
            self.spawn_monster()
            self.monster_present = True
            self.item_timer = random.uniform(ITEM_SPAWN_MIN, ITEM_SPAWN_MAX)
            self.obstacle_timer = random.uniform(OBSTACLE_SPAWN_MIN, OBSTACLE_SPAWN_MAX)
        elif level == "dungeon":
            self.monster_present = False
            self.item_timer = 0.0
            self.obstacle_timer = 0.0
            self.build_dungeon_level()
        elif level == "world":
            self.monster_present = False
            self.item_timer = 0.0
            self.obstacle_timer = 0.0
            self.init_world_level()
        else:
            self.monster_present = False
            self.item_timer = 0.0
            self.obstacle_timer = 0.0
            self.build_tmx_level()
            self.player_hitbox.center = self.player.rect.center

    # -------- Update Logic --------
    def update(self, dt):
        now = time.perf_counter()
        self.voice_level_ema = (1 - VOICE_LEVEL_EMA_ALPHA) * self.voice_level_ema + VOICE_LEVEL_EMA_ALPHA * (
            self.voice_manager.level if self.voice_active else 0.0
        )

        if self.state == GameState.HOME:
            self.intro_anim_time += dt
            return
        if self.state == GameState.SETTINGS:
            self.intro_anim_time += dt
            self.run_manager.update_timer(now, allow_timer=False)
            return
        if self.state == GameState.PAUSED:
            self.run_manager.update_timer(now, allow_timer=False)
            return
        if self.state == GameState.LEVEL_COMPLETE:
            self.run_manager.update_timer(now, allow_timer=False)
            return
        if self.game_over:
            self.run_manager.update_timer(now, allow_timer=False)
            return

        if self.run_manager.countdown_active:
            index = self.run_manager.countdown_index(now)
            if index is None:
                self.run_manager.stop_countdown()
                self.countdown_last_index = -1
            elif index != self.countdown_last_index:
                self.countdown_last_index = index
                if COUNTDOWN_SEQUENCE[index] == "GO!":
                    self.audio.play("countdown_go")
                else:
                    self.audio.play("countdown_beep")
            return

        self.run_manager.update_timer(now, allow_timer=True)
        self.survival_time = self.run_manager.active_play_time
        self.score = int(self.survival_time * 10) + self.player.coins
        self.best_score = max(self.best_score, self.score)
        if self.shake_timer > 0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer <= 0:
                self.shake_intensity = 0.0

        if self.run_manager.completed and self.state == GameState.PLAYING:
            self.state = GameState.LEVEL_COMPLETE
            self.clear_movement()
            self.level_focus_index = 0
            self.set_focus(self.level_buttons, self.level_focus_index)
            self.audio.play("level_pass")
            return

        # Process any queued voice phrases (wake word filtered in voice thread)
        if self.voice_active and self.state == GameState.PLAYING:
            self.voice_error = self.voice_manager.error_message
            self.process_voice_commands()
            if self.voice_simple_mode:
                self.voice_simple_timer = max(0.0, self.voice_simple_timer - dt)
                if self.voice_simple_timer <= 0:
                    self.voice_simple_mode = False
        else:
            self.voice_simple_mode = False
            self.voice_simple_timer = 0.0

        # Autopilot movement (before player update)
        if self.current_level == "arena":
            self.update_autopilot(dt)

        if self.current_level == "arena":
            # Timers
            if self.freeze_timer > 0:
                self.freeze_timer = max(0, self.freeze_timer - dt)
            if self.freeze_cooldown_timer > 0:
                self.freeze_cooldown_timer = max(0, self.freeze_cooldown_timer - dt)

            # Spawn items/obstacles
            self.item_timer -= dt
            if self.item_timer <= 0:
                self.spawn_item()
                self.item_timer = random.uniform(ITEM_SPAWN_MIN, ITEM_SPAWN_MAX)
            self.obstacle_timer -= dt
            if self.obstacle_timer <= 0:
                self.spawn_obstacle()
                self.obstacle_timer = random.uniform(OBSTACLE_SPAWN_MIN, OBSTACLE_SPAWN_MAX)

            # Decay items/obstacles
            for item in list(self.item_pickups):
                item.ttl -= dt
                if item.ttl <= 0:
                    self.item_pickups.remove(item)
            for obs in list(self.obstacles):
                obs.ttl -= dt
                if obs.ttl <= 0:
                    self.obstacles.remove(obs)
                    if self.player.is_hidden:
                        self.player.is_hidden = False

            # Update player
            moved = self.player.update(dt, self.commands)
        elif self.current_level == "dungeon":
            moved = self.update_dungeon(dt)
        elif self.current_level == "world":
            moved = self.update_world(dt)
        else:
            moved = self.update_tmx(dt)

        # Particles: footsteps when moving
        if moved and random.random() < 0.5:
            self.particles.append(
                Particle(
                    pos=[self.player.rect.centerx, self.player.rect.centery + 8],
                    vel=[random.uniform(-10, 10), random.uniform(-5, 5)],
                    radius=random.uniform(3, 5),
                    life=0.5,
                    color=(120, 120, 140, 110),
                )
            )

        if self.current_level == "arena":
            # Handle hiding inside bush/box
            overlapping_obs = any(self.player.rect.colliderect(o.rect) for o in self.obstacles)
            self.player.is_hidden = self.commands.hide and overlapping_obs

            # Item pickup
            for item in list(self.item_pickups):
                if self.player.rect.colliderect(item.rect):
                    # Allow replacing the held item
                    self.current_item = item.kind
                    self.item_pickups.remove(item)
                    break

            # Use item (one-shot)
            if self.commands.use_item and self.current_item:
                if self.current_item == "sword":
                    self.player.sword_timer = SWORD_DURATION
                elif self.current_item == "smoke":
                    self.player.smoke_timer = SMOKE_DURATION
                elif self.current_item == "monster_food":
                    lure_rect = pygame.Rect(0, 0, 18, 18)
                    lure_rect.center = self.player.rect.center
                    self.player.lure_rect = lure_rect
                    self.player.lure_timer = LURE_DURATION
                elif self.current_item == "armor":
                    self.player.armor_hits = 2
                self.current_item = None

            # Freeze command
            if self.commands.freeze and self.freeze_cooldown_timer <= 0:
                self.freeze_timer = FREEZE_DURATION
                self.freeze_cooldown_timer = FREEZE_COOLDOWN

        if self.current_level == "arena":
            # Monster lifecycle
            if self.monster_present:
                self.monster_timer -= dt
                if self.monster_timer <= 0:
                    self.monster_present = False
                    self.monster_respawn_timer = 1.0
            else:
                self.monster_respawn_timer -= dt
                if self.monster_respawn_timer <= 0:
                    self.spawn_monster()

            # Monster AI and collisions
            if self.monster_present and self.monster:
                frozen = self.freeze_timer > 0
                if not frozen:
                    self.monster.update(
                        dt,
                        hidden=self.player.is_hidden,
                        smoke_active=self.player.smoke_timer > 0,
                        player_moving=moved,
                    )

                # Sword kills on contact
                if self.player.sword_timer > 0 and self.player.rect.colliderect(self.monster.rect):
                    self.monster_present = False
                    self.monster_respawn_timer = 1.0
                    self.player.coins += COIN_MONSTER_REWARD
                    self.coins_total += COIN_MONSTER_REWARD
                    self.shake(SHAKE_KILL_INTENSITY, SHAKE_KILL_DURATION)
                    self.score += 50   # bonus score on kill

                # Monster attack
                player_pos = pygame.math.Vector2(self.player.rect.center)
                monster_pos = pygame.math.Vector2(self.monster.rect.center)
                dist = player_pos.distance_to(monster_pos)
                if self.player.iframes <= 0 and self.monster.can_attack(
                        self.player.is_hidden, self.player.smoke_timer > 0, dist) and dist <= MONSTER_ATTACK_RANGE:
                    self.shake(SHAKE_HIT_INTENSITY, SHAKE_HIT_DURATION)
                    self.player.hurt_flash = 0.3
                    self.player.iframes = IFRAMES_DURATION
                    if self.player.armor_hits > 0:
                        self.player.armor_hits -= 1
                        self.player.health = max(0, self.player.health - 1)
                        self.monster_present = False
                        self.monster_respawn_timer = 1.0
                    elif self.player.health > 1:
                        self.player.health -= 1
                        self.monster_present = False
                        self.monster_respawn_timer = 2.0
                    else:
                        self.game_over = True




        if self.current_level == "arena":
            # Smoke particles during invisibility
            if self.player.smoke_timer > 0 and random.random() < 0.6:
                self.particles.append(
                    Particle(
                        pos=[
                            self.player.rect.centerx + random.uniform(-8, 8),
                            self.player.rect.centery + random.uniform(-8, 8),
                        ],
                        vel=[random.uniform(-12, 12), random.uniform(-18, -6)],
                        radius=random.uniform(6, 10),
                        life=0.7,
                        color=(140, 140, 160, 130),
                    )
                )

        # Update particles
        for p in list(self.particles):
            p.life -= dt
            if p.life <= 0:
                self.particles.remove(p)
                continue
            p.pos[0] += p.vel[0] * dt
            p.pos[1] += p.vel[1] * dt

    def update_dungeon(self, dt: float) -> bool:
        old_rect = self.player.rect.copy()
        moved = self.player.update(dt, self.commands)
        if moved:
            new_rect = self.player.rect.copy()
            self.player.rect.x = new_rect.x
            self.player.rect.y = old_rect.y
            if any(self.player.rect.colliderect(w) for w in self.dungeon_walls):
                self.player.rect.x = old_rect.x
            self.player.rect.y = new_rect.y
            if any(self.player.rect.colliderect(w) for w in self.dungeon_walls):
                self.player.rect.y = old_rect.y

        target_pos = pygame.math.Vector2(self.player.rect.center)
        for ghost in self.dungeon_ghosts:
            ghost.update_visibility(dt)
            if not ghost.visible:
                continue
            ghost.update(dt, target_pos, self.dungeon_walls)
            if ghost.rect.colliderect(self.player.rect):
                self.game_over = True
        return moved

    def update_tmx(self, dt: float) -> bool:
        if not self.tmx_data:
            return False
        old_center = self.player.rect.center
        old_hitbox = self.player_hitbox.copy()
        moved = self.player.update(dt, self.commands, speed_override=TMX_PLAYER_SPEED)
        if moved:
            dx = self.player.rect.centerx - old_center[0]
            dy = self.player.rect.centery - old_center[1]
            hitbox = old_hitbox.move(dx, 0)
            if any(hitbox.colliderect(w) for w in self.tmx_wall_rects):
                hitbox.x = old_hitbox.x
            hitbox = hitbox.move(0, dy)
            if any(hitbox.colliderect(w) for w in self.tmx_wall_rects):
                hitbox.y = old_hitbox.y
            map_w = self.tmx_data.width * self.tmx_data.tilewidth
            map_h = self.tmx_data.height * self.tmx_data.tileheight
            hitbox.left = max(0, hitbox.left)
            hitbox.top = max(0, hitbox.top)
            hitbox.right = min(map_w, hitbox.right)
            hitbox.bottom = min(map_h, hitbox.bottom)
            self.player_hitbox = hitbox
            self.player.rect.center = hitbox.center

        for ghost in self.tmx_ghosts:
            ghost.update_visibility(dt)
            if not ghost.visible:
                continue
            ghost.update(dt, pygame.math.Vector2(self.player.rect.center), self.tmx_wall_rects)
            if ghost.rect.colliderect(self.player_hitbox):
                self.game_over = True

        map_w = self.tmx_data.width * self.tmx_data.tilewidth * MAP_SCALE
        map_h = self.tmx_data.height * self.tmx_data.tileheight * MAP_SCALE
        self.camera_x = max(
            0.0,
            min(self.player_hitbox.centerx * MAP_SCALE - WIDTH / 2, max(0.0, map_w - WIDTH)),
        )
        self.camera_y = max(
            0.0,
            min(self.player_hitbox.centery * MAP_SCALE - HEIGHT / 2, max(0.0, map_h - HEIGHT)),
        )
        return moved

    # -------- Drawing / Rendering --------
    def draw(self):
        if self.state == GameState.HOME:
            self.draw_home()
            pygame.display.flip()
            return
        if self.state == GameState.SETTINGS:
            self.draw_settings()
            pygame.display.flip()
            return

        # Render gameplay to offscreen surface so shake offset can be applied
        ox, oy = self._shake_offset()
        if ox != 0 or oy != 0:
            gameplay_surf = pygame.Surface((WIDTH, HEIGHT))
            old_screen = self.screen
            self.screen = gameplay_surf
            self.draw_gameplay()
            self.screen = old_screen
            self.screen.fill(SEPIA_DARKEST)
            self.screen.blit(gameplay_surf, (ox, oy))
        else:
            self.draw_gameplay()

        if self.state == GameState.PAUSED:
            self.draw_pause_overlay()
        if self.state == GameState.LEVEL_COMPLETE:
            self.draw_level_complete_overlay()
        if self.state == GameState.PLAYING and self.run_manager.countdown_active:
            self.draw_countdown_overlay()
        pygame.display.flip()

    def draw_gameplay(self):
        if self.current_level == "dungeon":
            self.draw_dungeon()
            return
        if self.current_level == "tmx":
            self.draw_tmx()
            return
        if self.current_level == "world":
            self.draw_world()
            return

        self.screen.fill(BACKGROUND_COLOR)

        # Subtle backdrop pattern
        backdrop = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for y in range(0, HEIGHT, 12):
            shade = 8 + (y % 24)
            pygame.draw.rect(backdrop, (shade, shade, shade + 4, 10), (0, y, WIDTH, 12))
        self.screen.blit(backdrop, (0, 0))

        for obs in self.obstacles:
            img = self.obstacle_imgs.get(obs.kind)
            if img:
                self.screen.blit(img, img.get_rect(center=obs.rect.center))
            else:
                color = (40, 120, 60) if obs.kind == "bush" else (120, 90, 60)
                pygame.draw.rect(self.screen, color, obs.rect)

        for item in self.item_pickups:
            img = self.item_imgs.get(item.kind)
            if img:
                self.screen.blit(img, img.get_rect(center=item.rect.center))
            else:
                pygame.draw.rect(self.screen, (255, 255, 255), item.rect)

        if self.monster_present:
            key = (
                "Brute"
                if self.monster.type_name.startswith("Brute")
                else "Seeker"
                if self.monster.type_name.startswith("Seeker")
                else "Lurker"
            )
            sprite = self.monster_imgs.get(key)
            self.monster.draw(self.screen, sprite=sprite)



        # Particles (smoke/footsteps)
        for p in self.particles:
            alpha = max(0, min(255, int(255 * min(1.0, p.life / 0.7))))
            rad = int(max(1, p.radius))
            surf = pygame.Surface((rad * 2, rad * 2), pygame.SRCALPHA)
            pygame.draw.circle(surf, (*p.color[:3], min(p.color[3], alpha)), (rad, rad), rad)
            self.screen.blit(surf, (p.pos[0] - rad, p.pos[1] - rad))

        self.player.draw(self.screen, sprite=self.player_img)
        self.apply_vision_effect()
        self.draw_ui()

    # ======================================================
    #  WORLD MAP LEVEL
    # ======================================================

    def init_world_level(self):
        """Set up the Eldmoor world map level."""
        sx, sy = SPAWN_POINTS["player_start"]
        self.player.rect.center = (WORLD_OFFSET_X + sx, sy)
        self.world_cam_y = max(0.0, float(sy - HEIGHT // 2))
        self.world_zone_msg = ""
        self.world_zone_msg_timer = 0.0
        self.world_last_zone_id = None

        # Spawn 3 ghosts in themed rooms (red, green, blue)
        ghost_rooms = [
            ("room_ghost_hollow", GHOST_COLORS[0], "chaser"),
            ("room_dungeon_east", GHOST_COLORS[1], "lurker"),
            ("room_crypt",        GHOST_COLORS[2], "patterner"),
        ]
        self.world_ghosts = []
        for room_id, color, behavior in ghost_rooms:
            region = get_region_by_id(room_id)
            if region:
                cx, cy = get_region_center(region)
                g = Ghost(WORLD_OFFSET_X + cx, cy, color)
                g.set_behavior(behavior)
                self.world_ghosts.append(g)

        # Pre-bake tree decoration circles for forest regions
        rng = random.Random(42)
        self.world_tree_detail = []
        for region in REGIONS:
            if region["type"] != "forest":
                continue
            shape = region["shape"]
            coords = region["coords"]
            if shape == "rect":
                rx, ry, rw, rh = coords
                area = rw * rh
            elif shape == "poly":
                xs = coords[0::2]; ys = coords[1::2]
                rx, ry = min(xs), min(ys)
                rw, rh = max(xs) - rx, max(ys) - ry
                area = rw * rh * 0.6
            else:
                continue
            count = max(4, int(area / 400))
            for _ in range(count):
                tx = rx + rng.randint(8, max(9, rw - 8))
                ty = ry + rng.randint(8, max(9, rh - 8))
                tr = rng.randint(7, 16)
                shade = rng.randint(0, 30)
                self.world_tree_detail.append((tx, ty, tr, shade))

    def _world_point_walkable(self, map_px: float, map_py: float) -> bool:
        """Return True if (map_px, map_py) in map coordinates is walkable."""
        for region in reversed(REGIONS):
            if point_in_region(region, map_px, map_py):
                return region["type"] in WALKABLE
        return False  # void / outside map

    def _world_player_collides(self) -> bool:
        """Check if any corner of the player rect is in a solid region."""
        r = self.player.rect
        corners = [
            (r.left  - WORLD_OFFSET_X, r.top),
            (r.right - WORLD_OFFSET_X, r.top),
            (r.left  - WORLD_OFFSET_X, r.bottom),
            (r.right - WORLD_OFFSET_X, r.bottom),
            (r.centerx - WORLD_OFFSET_X, r.centery),
        ]
        return any(not self._world_point_walkable(px, py) for px, py in corners)

    def update_world(self, dt: float) -> bool:
        """Update world-map level physics, ghosts, zone detection."""
        old_rect = self.player.rect.copy()
        moved = False

        # Compute movement direction from commands (bypass screen-clamped player.update)
        move_dir = pygame.math.Vector2(0, 0)
        if self.commands.move_up:    move_dir.y -= 1
        if self.commands.move_down:  move_dir.y += 1
        if self.commands.move_left:  move_dir.x -= 1
        if self.commands.move_right: move_dir.x += 1

        if move_dir.length_squared() > 0:
            move_dir = move_dir.normalize()
            self.player.facing = move_dir
            speed = PLAYER_SPEED * (RUN_MULTIPLIER if self.commands.run else 1.0)
            dx = move_dir.x * speed * dt
            dy = move_dir.y * speed * dt
            moved = True

            # X-axis collision
            self.player.rect.x = old_rect.x + int(dx)
            self.player.rect.y = old_rect.y
            if self._world_player_collides():
                self.player.rect.x = old_rect.x

            # Y-axis collision
            self.player.rect.y = old_rect.y + int(dy)
            if self._world_player_collides():
                self.player.rect.y = old_rect.y

            # World bounds
            self.player.rect.left   = max(self.player.rect.left,   WORLD_OFFSET_X)
            self.player.rect.right  = min(self.player.rect.right,  WORLD_OFFSET_X + WORLD_MAP_W)
            self.player.rect.top    = max(self.player.rect.top,    0)
            self.player.rect.bottom = min(self.player.rect.bottom, WORLD_MAP_H)

        # Player timers
        if self.player.smoke_timer > 0:
            self.player.smoke_timer = max(0.0, self.player.smoke_timer - dt)
        if self.player.sword_timer > 0:
            self.player.sword_timer = max(0.0, self.player.sword_timer - dt)
        if self.commands.turn_around_requested:
            self.player.facing *= -1
        self.commands.turn_around_requested = False

        # Camera: vertical scroll only
        target_cam_y = self.player.rect.centery - HEIGHT // 2
        self.world_cam_y = max(0.0, min(float(target_cam_y), float(WORLD_MAP_H - HEIGHT)))

        # Ghost updates (world-space coords)
        target_pos = pygame.math.Vector2(self.player.rect.center)
        for ghost in self.world_ghosts:
            ghost.update_visibility(dt)
            if not ghost.visible:
                continue
            ghost.update(dt, target_pos, [])
            if ghost.rect.colliderect(self.player.rect):
                self.game_over = True

        # Zone / special area detection
        map_px = self.player.rect.centerx - WORLD_OFFSET_X
        map_py = float(self.player.rect.centery)
        zone_id = None
        for region in reversed(REGIONS):
            if point_in_region(region, map_px, map_py):
                zone_id = region["id"]
                break
        if zone_id != self.world_last_zone_id:
            self.world_last_zone_id = zone_id
            if zone_id and zone_id in SPECIAL_ZONES:
                self.world_zone_msg = SPECIAL_ZONES[zone_id]["message"]
                self.world_zone_msg_timer = 3.5
        if self.world_zone_msg_timer > 0:
            self.world_zone_msg_timer -= dt

        return moved

    def draw_world(self):
        """Render the Eldmoor world map."""
        self.screen.fill(WORLD_TERRAIN_COLORS["void"])
        cam_y = int(self.world_cam_y)
        ox = WORLD_OFFSET_X

        # -- Draw terrain regions --
        for region in REGIONS:
            rtype  = region["type"]
            shape  = region["shape"]
            coords = region["coords"]
            color  = WORLD_TERRAIN_COLORS.get(rtype, (40, 40, 40))
            border = WORLD_BORDER_COLORS.get(rtype, (20, 20, 20))

            if shape == "rect":
                x, y, w, h = coords
                r = pygame.Rect(ox + x, y - cam_y, w, h)
                if r.bottom < 0 or r.top > HEIGHT:
                    continue
                pygame.draw.rect(self.screen, color, r)
                pygame.draw.rect(self.screen, border, r, 1)

            elif shape == "poly":
                pts = [(ox + coords[i*2], coords[i*2+1] - cam_y)
                       for i in range(len(coords) // 2)]
                on_screen = any(0 <= py <= HEIGHT for _, py in pts)
                if not on_screen:
                    continue
                pygame.draw.polygon(self.screen, color, pts)
                pygame.draw.polygon(self.screen, border, pts, 1)

            elif shape == "circ":
                cx, cy, r = coords
                screen_cy = cy - cam_y
                if screen_cy + r < 0 or screen_cy - r > HEIGHT:
                    continue
                pygame.draw.circle(self.screen, color, (ox + cx, screen_cy), r)
                pygame.draw.circle(self.screen, border, (ox + cx, screen_cy), r, 2)

        # -- Forest tree decoration --
        for (tx, ty, tr, shade) in self.world_tree_detail:
            sy = ty - cam_y
            if sy + tr < 0 or sy - tr > HEIGHT:
                continue
            base = WORLD_TERRAIN_COLORS["forest"]
            c = (min(255, base[0] + shade), min(255, base[1] + shade + 18), min(255, base[2] + shade))
            pygame.draw.circle(self.screen, c, (ox + tx, sy), tr)

        # -- Road/path texture lines --
        for region in REGIONS:
            if region["type"] != "path" or region["shape"] != "rect":
                continue
            x, y, w, h = region["coords"]
            ry = y - cam_y
            if ry + h < 0 or ry > HEIGHT:
                continue
            line_color = (105, 88, 58)
            if w > h:  # horizontal road: dashed centre line
                cy2 = ry + h // 2
                for lx in range(ox + x + 10, ox + x + w - 10, 20):
                    pygame.draw.line(self.screen, line_color, (lx, cy2), (lx + 10, cy2), 1)
            else:  # vertical road
                cx2 = ox + x + w // 2
                for ly in range(ry + 10, ry + h - 10, 20):
                    pygame.draw.line(self.screen, line_color, (cx2, ly), (cx2, ly + 10), 1)

        # -- Water shimmer --
        t = pygame.time.get_ticks() / 1000.0
        for region in REGIONS:
            if region["type"] != "water":
                continue
            shape = region["shape"]
            coords = region["coords"]
            if shape == "poly":
                xs = coords[0::2]; ys = coords[1::2]
                rx, ry2 = min(xs), min(ys)
                rw2 = max(xs) - rx
            else:
                rx, ry2, rw2, _ = coords
            shimmer_color = (20, 50, 120)
            for i in range(4):
                wave_x = ox + rx + int((rw2 * 0.1) * math.sin(t * 1.2 + i * 1.5))
                wave_y = ry2 - cam_y + 20 + i * 30
                if 0 <= wave_y <= HEIGHT:
                    pygame.draw.line(self.screen, shimmer_color,
                                     (wave_x, wave_y), (wave_x + rw2 // 3, wave_y), 2)

        # -- Room icons + small name labels --
        label_font = self.alt_font
        for region in REGIONS:
            if not region["label"]:
                continue
            cx2, cy2 = get_region_center(region)
            sy2 = cy2 - cam_y
            if sy2 < -40 or sy2 > HEIGHT + 40:
                continue
            icon = self.world_icons.get(region["id"])
            if icon:
                icon_rect = icon.get_rect(center=(ox + cx2, sy2 - 4))
                self.screen.blit(icon, icon_rect)
                # Small label below icon
                lbl = label_font.render(region["label"], True, (220, 210, 170))
                self.screen.blit(lbl, lbl.get_rect(center=(ox + cx2, sy2 + 18)))
            else:
                # Paths and unnamed regions: just a small label
                if region["type"] not in ("void",) and region["label"]:
                    lbl = label_font.render(region["label"], True, (180, 170, 140))
                    self.screen.blit(lbl, lbl.get_rect(center=(ox + cx2, sy2)))

        # -- Ghosts (world-space y → screen y) --
        for ghost in self.world_ghosts:
            if not ghost.visible:
                continue
            sx2 = ghost.rect.centerx
            sy2 = ghost.rect.centery - cam_y
            orig = ghost.rect.center
            ghost.rect.center = (sx2, sy2)
            ghost.draw(self.screen)
            ghost.rect.center = orig

        # -- Player (world-space y → screen y) --
        player_screen_y = self.player.rect.centery - cam_y
        orig_center = self.player.rect.center
        self.player.rect.center = (self.player.rect.centerx, player_screen_y)
        self.player.draw(self.screen, sprite=self.player_img)
        self.player.rect.center = orig_center  # restore world coords

        # -- Vision darkness --
        screen_center = (self.player.rect.centerx, player_screen_y)
        self.apply_vision_effect(center_override=screen_center)

        # -- Zone message banner --
        if self.world_zone_msg_timer > 0 and self.world_zone_msg:
            alpha = min(255, int(255 * min(1.0, self.world_zone_msg_timer)))
            msg_surf = self.font.render(self.world_zone_msg, True, (255, 230, 120))
            msg_surf.set_alpha(alpha)
            bg = pygame.Surface((msg_surf.get_width() + 24, msg_surf.get_height() + 12), pygame.SRCALPHA)
            bg.fill((0, 0, 0, 140))
            bx = WIDTH // 2 - bg.get_width() // 2
            by = HEIGHT // 2 - 80
            self.screen.blit(bg, (bx, by))
            self.screen.blit(msg_surf, msg_surf.get_rect(center=(WIDTH // 2, by + bg.get_height() // 2)))

        self.draw_ui()

    def draw_map(self):
        offset = self.dungeon_offset
        for y, row in enumerate(self.dungeon_layout):
            for x, cell in enumerate(row):
                pos = (int(offset.x + x * DRAW_TILE_SIZE), int(offset.y + y * DRAW_TILE_SIZE))
                if cell == "#":
                    if self.dungeon_wall_tile:
                        tile = pygame.transform.scale(self.dungeon_wall_tile, (DRAW_TILE_SIZE, DRAW_TILE_SIZE))
                        self.screen.blit(tile, pos)
                    else:
                        pygame.draw.rect(self.screen, (60, 60, 70), (*pos, DRAW_TILE_SIZE, DRAW_TILE_SIZE))
                else:
                    if self.dungeon_floor_tile:
                        tile = pygame.transform.scale(self.dungeon_floor_tile, (DRAW_TILE_SIZE, DRAW_TILE_SIZE))
                        self.screen.blit(tile, pos)
                    else:
                        pygame.draw.rect(self.screen, (25, 25, 35), (*pos, DRAW_TILE_SIZE, DRAW_TILE_SIZE))

    def draw_dungeon(self):
        self.screen.fill((10, 10, 15))
        self.draw_map()

        for ghost in self.dungeon_ghosts:
            ghost.draw(self.screen)

        self.player.draw(self.screen, sprite=self.player_img)
        self.draw_ui()

    def draw_tmx(self):
        self.screen.fill((8, 8, 12))
        if not self.tmx_data:
            self.draw_ui()
            return
        for layer in self.tmx_data.visible_layers:
            if isinstance(layer, pytmx.TiledTileLayer):
                for x, y, gid in layer:
                    if gid == 0:
                        continue
                    tile = self.tmx_scaled_tiles.get(gid)
                    if tile is None:
                        raw = self.tmx_data.get_tile_image_by_gid(gid)
                        if raw:
                            tile = pygame.transform.scale(raw, (DRAW_TILE_SIZE, DRAW_TILE_SIZE))
                            self.tmx_scaled_tiles[gid] = tile
                    if tile:
                        pos = (x * DRAW_TILE_SIZE - self.camera_x, y * DRAW_TILE_SIZE - self.camera_y)
                        self.screen.blit(tile, pos)

        player_center = (self.player_hitbox.centerx * MAP_SCALE - self.camera_x, self.player_hitbox.centery * MAP_SCALE - self.camera_y)
        self.draw_player_tmx(player_center)

        for ghost in self.tmx_ghosts:
            if not ghost.visible:
                continue
            ghost_center = (ghost.rect.centerx * MAP_SCALE - self.camera_x, ghost.rect.centery * MAP_SCALE - self.camera_y)
            self.draw_ghost_tmx(ghost, ghost_center)
        self.draw_ui()

    def draw_player_tmx(self, center_pos: tuple[float, float]):
        if self.player_img:
            sprite = pygame.transform.scale(self.player_img, (PLAYER_DRAW_SIZE, PLAYER_DRAW_SIZE))
            rect = sprite.get_rect(center=(int(center_pos[0]), int(center_pos[1])))
            self.screen.blit(sprite, rect)
        else:
            rect = pygame.Rect(0, 0, PLAYER_DRAW_SIZE, PLAYER_DRAW_SIZE)
            rect.center = (int(center_pos[0]), int(center_pos[1]))
            pygame.draw.rect(self.screen, PLAYER_COLOR, rect, border_radius=4)

    def draw_ghost_tmx(self, ghost: Ghost, center_pos: tuple[float, float]):
        orig_center = ghost.rect.center
        ghost.rect.center = (int(center_pos[0]), int(center_pos[1]))
        ghost.draw(self.screen)
        ghost.rect.center = orig_center

    def draw_home(self):
        self.screen.fill(BACKGROUND_COLOR)
        self.draw_intro_background(self.last_dt)
        title = self.title_font.render("OH MY GOODNESS", True, (255, 220, 180))
        subtitle = self.font.render("Survive the room. One monster at a time.", True, (200, 200, 200))
        prompt = self.font.render("Press ENTER/SPACE or click Play", True, (180, 220, 255))
        title_rect = title.get_rect(center=(WIDTH // 2, 80))
        subtitle_rect = subtitle.get_rect(center=(WIDTH // 2, 110))
        prompt_rect = prompt.get_rect(center=(WIDTH // 2, HEIGHT - 50))
        self.screen.blit(title, title_rect)
        self.screen.blit(subtitle, subtitle_rect)

        for button in self.home_buttons:
            button.draw(self.screen)

        self.screen.blit(prompt, prompt_rect)

    def draw_settings(self):
        self.screen.fill(BACKGROUND_COLOR)
        self.draw_intro_background(self.last_dt)
        title = self.title_font.render("SETTINGS", True, (255, 220, 180))
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 90)))

        # Show music status
        music_status = "ON" if self.audio.music_enabled else "OFF"
        status_color = (120, 200, 140) if self.audio.music_enabled else (200, 100, 100)
        status_text = self.font.render(f"Music: {music_status}", True, status_color)
        self.screen.blit(status_text, status_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 60)))

        volume_text = self.font.render(f"Music Volume: {int(self.audio.music_volume * 100)}%", True, (220, 220, 230))
        self.screen.blit(volume_text, volume_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 20)))

        bar_width = 280
        bar_height = 16
        bar_rect = pygame.Rect(0, 0, bar_width, bar_height)
        bar_rect.center = (WIDTH // 2, HEIGHT // 2 + 8)
        pygame.draw.rect(self.screen, (40, 45, 60), bar_rect, border_radius=6)
        fill_width = int(bar_width * self.audio.music_volume)
        if fill_width > 0:
            fill_rect = pygame.Rect(bar_rect.left, bar_rect.top, fill_width, bar_height)
            pygame.draw.rect(self.screen, (120, 200, 140), fill_rect, border_radius=6)
        pygame.draw.rect(self.screen, (200, 200, 210), bar_rect, 2, border_radius=6)

        hint = self.alt_font.render("Use Left/Right or buttons to adjust. ESC to return.", True, (180, 180, 190))
        self.screen.blit(hint, hint.get_rect(center=(WIDTH // 2, HEIGHT - 60)))

        for button in self.settings_buttons:
            button.draw(self.screen)

    def draw_pause_overlay(self):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        self.screen.blit(overlay, (0, 0))
        title = self.title_font.render("PAUSED", True, (230, 230, 255))
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 90)))
        for button in self.pause_buttons:
            button.draw(self.screen)

    def draw_level_complete_overlay(self):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 10, 20, 180))
        self.screen.blit(overlay, (0, 0))
        title = self.title_font.render("LEVEL PASS", True, (255, 220, 180))
        time_line = self.font.render(f"Time Survived: {self.run_manager.active_play_time:0.1f}s", True, (220, 220, 230))
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 120)))
        self.screen.blit(time_line, time_line.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 70)))
        for button in self.level_buttons:
            button.draw(self.screen)

    def draw_countdown_overlay(self):
        now = time.perf_counter()
        text = self.run_manager.countdown_text(now)
        if not text:
            return
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 130))
        self.screen.blit(overlay, (0, 0))
        font = pygame.font.SysFont("consolas", 96, bold=True)
        label = font.render(text, True, (255, 240, 200))
        self.screen.blit(label, label.get_rect(center=(WIDTH // 2, HEIGHT // 2)))

    def apply_vision_effect(self, center_override=None):
        """Warm amber lantern-glow darkness effect."""
        darkness = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        darkness.fill((18, 14, 8, 235))   # sepia-tinted near-black

        center = center_override if center_override is not None else self.player.rect.center
        radius = SMALL_VISION + (50 if self.player.smoke_timer > 0 else 0)
        cx, cy = int(center[0]), int(center[1])

        # Punched-out lantern glow — layered from inside out
        #  inner bright amber core → warm mid → faded → dark edge
        layers = [
            (radius,       18, 14, 8,   235),   # outer fog (same as bg — fully opaque)
            (radius,       18, 14, 8,   220),
            (int(radius*0.85), 30, 22, 10, 180),
            (int(radius*0.72), 50, 38, 16, 120),
            (int(radius*0.58), 90, 68, 24,  60),
            (int(radius*0.42), 140, 108, 40, 20),
            (int(radius*0.28), 18, 14, 8,    0),  # fully transparent core
        ]

        for r, lr, lg, lb, la in layers:
            pygame.draw.circle(darkness, (lr, lg, lb, la), (cx, cy), max(4, r))

        # Subtle warm inner glow bloom
        bloom = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        for i in range(3):
            br = int(radius * 0.35 * (1 - i * 0.3))
            ba = int(22 - i * 6)
            pygame.draw.circle(bloom, (200, 150, 60, ba), (radius, radius), br)
        darkness.blit(bloom, (cx - radius, cy - radius), special_flags=pygame.BLEND_RGBA_SUB)

        self.screen.blit(darkness, (0, 0))

    def draw_voice_indicator(self, x: int, y: int):
        voice_state = self.voice_manager.state if self.voice_available else VoiceState.ERROR
        active_hearing = (
            self.voice_active
            and voice_state in (VoiceState.LISTENING, VoiceState.PROCESSING, VoiceState.RESULT)
        )
        level = self.voice_level_ema if self.voice_active else 0.0
        level = max(0.0, min(1.0, level))
        if self.voice_active and voice_state == VoiceState.WARMING_UP:
            base_color = (160, 200, 220)
        elif active_hearing and level > 0.05:
            green_boost = int(100 + 120 * level)
            base_color = (120, min(255, green_boost), 120)
        else:
            base_color = (130, 130, 140)

        size = 42
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        cx, cy = size // 2, size // 2 + 2
        mic_body = pygame.Rect(0, 0, 14, 18)
        mic_body.center = (cx, cy - 4)
        pygame.draw.rect(surf, base_color, mic_body, border_radius=6)
        pygame.draw.circle(surf, base_color, (cx, cy - 13), 7)
        pygame.draw.rect(surf, base_color, (cx - 2, cy + 4, 4, 8))
        pygame.draw.line(surf, base_color, (cx - 8, cy + 12), (cx + 8, cy + 12), 3)

        wave_alpha = 60
        if active_hearing and level > 0.02:
            wave_alpha = int(80 + 160 * level)
        wave_color = (*base_color, wave_alpha)
        for radius, width in ((14, 2), (19, 2), (24, 2)):
            rect = pygame.Rect(0, 0, radius * 2, radius * 2)
            rect.center = (cx, cy - 6)
            pygame.draw.arc(surf, wave_color, rect, math.radians(-40), math.radians(40), width)

        self.screen.blit(surf, (x, y))

    def _draw_heart(self, surf, cx, cy, size, filled):
        """Draw a pixel heart icon. filled=True for full, False for empty."""
        s = max(4, size)
        # Heart shape via two circles + triangle approximation
        color = (200, 40, 40) if filled else (80, 40, 40)
        outline = (120, 20, 20) if filled else (50, 25, 25)
        # Draw filled heart using circles and polygon
        r = s // 3
        left_cx = cx - r // 2
        right_cx = cx + r // 2
        top_cy = cy - s // 6
        pygame.draw.circle(surf, color, (left_cx, top_cy), r)
        pygame.draw.circle(surf, color, (right_cx, top_cy), r)
        pts = [
            (cx - s // 2, top_cy),
            (cx + s // 2, top_cy),
            (cx, cy + s // 2),
        ]
        pygame.draw.polygon(surf, color, pts)
        # Outline
        pygame.draw.circle(surf, outline, (left_cx, top_cy), r, 1)
        pygame.draw.circle(surf, outline, (right_cx, top_cy), r, 1)
        pygame.draw.polygon(surf, outline, pts, 1)

    def _draw_coin_icon(self, surf, cx, cy, size):
        """Draw a gold coin icon."""
        r = max(3, size // 2)
        pygame.draw.circle(surf, SEPIA_GOLD, (cx, cy), r)
        pygame.draw.circle(surf, (240, 200, 60), (cx - 1, cy - 1), max(1, r - 2))
        pygame.draw.circle(surf, (160, 120, 20), (cx, cy), r, 1)

    def _draw_status_pip(self, surf, cx, cy, size, color, pct):
        """Draw a small cooldown arc pip (0.0-1.0 fill)."""
        r = max(4, size // 2)
        pygame.draw.circle(surf, (40, 35, 25), (cx, cy), r)
        if pct > 0:
            end_angle = math.radians(-90 + 360 * pct)
            rect = pygame.Rect(cx - r, cy - r, r * 2, r * 2)
            try:
                pygame.draw.arc(surf, color, rect, math.radians(-90), end_angle, max(1, r - 1))
            except Exception:
                pass
        pygame.draw.circle(surf, (80, 70, 50), (cx, cy), r, 1)

    def draw_ui(self):
        # ── LEFT HUD PANEL ────────────────────────────────────────────────
        # Background pill
        hud_w, hud_h = 196, 80
        hud_bg = pygame.Surface((hud_w, hud_h), pygame.SRCALPHA)
        hud_bg.fill((22, 18, 12, 200))
        pygame.draw.rect(hud_bg, (80, 70, 50, 180), hud_bg.get_rect(), 1)
        self.screen.blit(hud_bg, (8, 8))

        # Hearts row
        heart_size = 20
        heart_y = 8 + 16
        max_h = getattr(self.player, "health", 3)
        max_h = min(max_h, MAX_HEALTH)
        for i in range(MAX_HEALTH):
            hx = 8 + 14 + i * (heart_size + 5)
            filled = i < max_h
            self._draw_heart(self.screen, hx, heart_y, heart_size, filled)

        # Coin row
        coin_y = 8 + 44
        self._draw_coin_icon(self.screen, 8 + 14, coin_y, 16)
        coins = getattr(self.player, "coins", 0)
        coin_text = self.font.render(f"x {coins}", True, SEPIA_GOLD)
        self.screen.blit(coin_text, (8 + 26, coin_y - 8))

        # Score & time  (compact, right of hearts)
        score_lbl = self.alt_font.render(
            f"Score {self.score}  Best {self.best_score}  {self.run_manager.active_play_time:.0f}s",
            True, SEPIA_PAPER)
        self.screen.blit(score_lbl, (8 + 4, 8 + hud_h + 3))

        # ── STATUS PIPS (sword / smoke / freeze / dash) ───────────────────
        pip_x_start = 8 + hud_w + 10
        pip_y = 8 + hud_h // 2
        pip_size = 24
        pip_gap = pip_size + 6
        pip_idx = 0

        def draw_pip(label, color, pct):
            nonlocal pip_idx
            px = pip_x_start + pip_idx * pip_gap
            self._draw_status_pip(self.screen, px, pip_y, pip_size, color, pct)
            lbl = self.alt_font.render(label, True, SEPIA_STONE)
            self.screen.blit(lbl, (px - len(label) * 3, pip_y + pip_size // 2 + 2))
            pip_idx += 1

        if hasattr(self.player, "sword_timer") and self.player.sword_timer > 0:
            sword_max = 5.0
            draw_pip("SWD", (220, 200, 80), self.player.sword_timer / sword_max)
        if hasattr(self.player, "smoke_timer") and self.player.smoke_timer > 0:
            smoke_max = 8.0
            draw_pip("SMK", (160, 180, 200), self.player.smoke_timer / smoke_max)
        if self.freeze_timer > 0:
            freeze_max = 4.0
            draw_pip("ICE", (120, 200, 255), self.freeze_timer / freeze_max)
        elif self.freeze_cooldown_timer > 0:
            freeze_cd_max = 10.0
            draw_pip("CD", (80, 80, 120), 1.0 - self.freeze_cooldown_timer / freeze_cd_max)
        # Dash cooldown
        dash_cd = getattr(self.player, "dash_cooldown_timer", 0)
        if dash_cd > 0:
            draw_pip("DSH", (200, 140, 255), 1.0 - dash_cd / DASH_COOLDOWN)

        # ── VOICE PANEL (top-right) ────────────────────────────────────────
        if not self.voice_available:
            status = "Voice: off (V to retry)"
            phrase = self.voice_error or "Install mic/speech deps"
            status_color = (200, 100, 100)
        else:
            voice_state = self.voice_manager.state
            if self.voice_active:
                label = voice_state.replace("_", " ").lower()
                status = f"Voice: {label} (V to mute)"
                if voice_state == VoiceState.ERROR:
                    phrase = self.voice_manager.error_message or "Mic error"
                    status_color = (200, 100, 100)
                elif voice_state == VoiceState.PROCESSING:
                    phrase = "Processing speech..."
                    status_color = (220, 200, 100)
                elif voice_state == VoiceState.WARMING_UP:
                    phrase = "Warming up..."
                    status_color = (140, 180, 210)
                else:
                    phrase = (
                        f"Last: {self.last_voice_phrase}"
                        if self.last_voice_phrase
                        else "Say 'bobby' then command"
                    )
                    status_color = (120, 200, 120)
            else:
                if voice_state == VoiceState.ERROR:
                    status = "Voice: error (V to retry)"
                    phrase = self.voice_manager.error_message or "Mic error"
                    status_color = (200, 100, 100)
                else:
                    status = "Voice: off (V to listen)"
                    phrase = "Press V to enable mic"
                    status_color = (200, 150, 100)

        vp = pygame.Surface((340, 52), pygame.SRCALPHA)
        vp.fill((22, 18, 12, 190))
        pygame.draw.rect(vp, (80, 70, 50, 180), vp.get_rect(), 1)
        self.screen.blit(vp, (WIDTH - 350, 8))
        self.screen.blit(self.font.render(status, True, status_color), (WIDTH - 342, 13))
        self.screen.blit(self.alt_font.render(phrase, True, SEPIA_STONE), (WIDTH - 342, 36))
        self.draw_voice_indicator(WIDTH - 26, 16)

        # ── BOTTOM HINT BAR (compact, single line) ────────────────────────
        hint = "WASD Move  Shift Run  H Hide  E Use  F Freeze  Space Dash  P Pause"
        hint_surf = self.alt_font.render(hint, True, SEPIA_MID)
        hint_bg = pygame.Surface((hint_surf.get_width() + 12, hint_surf.get_height() + 6), pygame.SRCALPHA)
        hint_bg.fill((22, 18, 12, 160))
        self.screen.blit(hint_bg, (WIDTH // 2 - hint_bg.get_width() // 2, HEIGHT - hint_surf.get_height() - 10))
        self.screen.blit(hint_surf, (WIDTH // 2 - hint_surf.get_width() // 2, HEIGHT - hint_surf.get_height() - 7))

        # ── GAME OVER OVERLAY ────────────────────────────────────────────
        if self.game_over:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((22, 18, 12, 140))
            self.screen.blit(overlay, (0, 0))
            msg1 = self.font.render("YOU DIED", True, SEPIA_DANGER)
            msg2 = self.alt_font.render("Press Enter or Space to restart", True, SEPIA_PAPER)
            self.screen.blit(msg1, msg1.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 20)))
            self.screen.blit(msg2, msg2.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 14)))


    def draw_intro_background(self, dt: float):
        # Gradient sky
        for y in range(0, HEIGHT, 4):
            shade = int(10 + 30 * (y / HEIGHT))
            pygame.draw.rect(self.screen, (shade, shade, shade + 10), (0, y, WIDTH, 4))

        # Ground band
        pygame.draw.rect(self.screen, (20, 40, 25), (0, HEIGHT * 0.7, WIDTH, HEIGHT * 0.3))

        # Portal / ominous structure
        center_x = int(WIDTH * 0.7)
        center_y = int(HEIGHT * 0.55)
        pygame.draw.circle(self.screen, (40, 60, 50), (center_x, center_y), 110)
        pygame.draw.circle(self.screen, (25, 35, 30), (center_x, center_y), 80)
        glow_phase = 0.5 + 0.5 * math.sin(self.intro_anim_time * 2.2)
        glow_color = (int(60 + 60 * glow_phase), int(110 + 60 * glow_phase), int(70 + 40 * glow_phase))
        pygame.draw.circle(self.screen, (80, 140, 90), (center_x, center_y), 55, 3)
        pygame.draw.circle(self.screen, glow_color, (center_x, center_y), 35, 0)
        pygame.draw.rect(self.screen, (30, 50, 40), (center_x - 60, center_y - 10, 120, 60), 0, border_radius=12)
        pygame.draw.rect(self.screen, (10, 15, 10), (center_x - 45, center_y + 8, 90, 40))
        # Hanging vines
        for dx in (-40, 0, 40):
            pygame.draw.line(self.screen, (30, 80, 40), (center_x + dx, center_y - 60), (center_x + dx, center_y - 10), 3)

        # Player silhouette
        pygame.draw.rect(self.screen, (25, 20, 20), (center_x - 12, int(HEIGHT * 0.7) - 24, 24, 24))
        pygame.draw.rect(self.screen, (35, 30, 30), (center_x - 8, int(HEIGHT * 0.7) - 32, 16, 10))

        # Foreground foliage silhouettes
        for x in range(0, WIDTH, 80):
            pygame.draw.ellipse(self.screen, (15, 25, 20), (x, HEIGHT * 0.78, 90, 40))
        for x in range(0, WIDTH, 130):
            pygame.draw.ellipse(self.screen, (10, 18, 15), (x - 30, HEIGHT * 0.8, 120, 55))

        # Firefly particles
        self.spawn_intro_particles()
        for p in list(self.intro_particles):
            p["life"] -= dt
            if p["life"] <= 0:
                self.intro_particles.remove(p)
                continue
            p["pos"][0] += p["vel"][0] * dt
            p["pos"][1] += p["vel"][1] * dt
            alpha = max(40, min(255, int(255 * (p["life"] / p["max_life"]))))
            surf = pygame.Surface((4, 4), pygame.SRCALPHA)
            surf.fill((180, 220, 120, alpha))
            self.screen.blit(surf, (p["pos"][0], p["pos"][1]))

        # Flicker overlay
        flicker_alpha = int(12 + 8 * math.sin(self.intro_anim_time * 7))
        flicker = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        flicker.fill((30, 50, 30, flicker_alpha))
        self.screen.blit(flicker, (0, 0))

    def spawn_intro_particles(self):
        while len(self.intro_particles) < 50:
            x = random.randint(0, WIDTH)
            y = random.randint(int(HEIGHT * 0.3), HEIGHT - 60)
            speed = random.uniform(10, 25)
            vx = random.uniform(-8, 8)
            vy = -speed
            life = random.uniform(2.5, 4.5)
            self.intro_particles.append(
                {"pos": [x, y], "vel": [vx, vy], "life": life, "max_life": life}
            )

    # -------- Main Loop --------
    def run(self):
        while self.running:
            active_fps = FPS if self.state == GameState.PLAYING else 20
            dt = self.clock.tick(active_fps) / 1000.0
            dt = min(dt, 0.05)  # cap delta to avoid large jumps
            self.last_dt = dt
            self.handle_events()
            self.update(dt)
            self.draw()
        if self.voice_active:
            self.voice_manager.stop()
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()
