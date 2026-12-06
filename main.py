"""PaletteCraft - a color palette generator built on color theory (Kivy)."""
import colorsys
import json
import os
import random

from kivy.app import App
from kivy.core.clipboard import Clipboard
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle
from kivy.graphics.texture import Texture
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import (BooleanProperty, ListProperty, NumericProperty, ObjectProperty,
                             StringProperty)
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.screenmanager import Screen
from kivy.uix.slider import Slider
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex, platform

from palette import (THEORIES, THEORY_ORDER, generate, hex_to_hsv, hsv_to_hex,
                     normalize_hex, random_base, reshuffle_full,
                     reshuffle_keys)

Window.clearcolor = (0.04, 0.07, 0.15, 1)
if platform not in ("android", "ios"):
    Window.size = (400, 800)  # phone-shaped window when testing on desktop

QUICK_PICKS = ["#FF6B9D", "#FF8E72", "#FFC857", "#B6FF61",
               "#61FFE0", "#4D9BFF", "#A78BFA"]


# ---------------------------------------------------------------- widgets
class Card(BoxLayout):
    bg = ListProperty([0.07, 0.11, 0.21, 1])
    radius = ListProperty([0])


class TheoryCard(ButtonBehavior, Card):
    key = StringProperty("")
    title = StringProperty("")
    desc = StringProperty("")


class SavedCard(Card):
    index = NumericProperty(0)
    title = StringProperty("")


class PillButton(Button):
    bg = ListProperty([0.42, 0.39, 1, 1])
    outline = ListProperty([0, 0, 0, 0])


class Dot(Widget):
    rgba = ListProperty([1, 1, 1, 1])


class QuickDot(ButtonBehavior, Dot):
    pass


class Chip(Widget):
    rgba = ListProperty([1, 1, 1, 1])


class Swatch(ButtonBehavior, BoxLayout):
    hex_text = StringProperty("#000000")
    index = NumericProperty(0)
    lockable = BooleanProperty(False)
    locked = BooleanProperty(False)


class HomeScreen(Screen):
    pass


class TheoryScreen(Screen):
    pass


class ResultScreen(Screen):
    pass


class SavedScreen(Screen):
    pass


_HUE_TEX = None


def make_hue_texture():
    global _HUE_TEX
    if _HUE_TEX is None:
        _HUE_TEX = _build_hue_texture()
    return _HUE_TEX


class HueSlider(Slider):
    """Slider that draws its own rainbow track, so it always lines up."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bar = RoundedRectangle(texture=make_hue_texture(),
                                         radius=[dp(7)])
        self.bind(pos=self._update_bar, size=self._update_bar,
                  padding=self._update_bar)
        self._update_bar()

    def _update_bar(self, *args):
        self._bar.pos = (self.x + self.padding, self.center_y - dp(7))
        self._bar.size = (max(0, self.width - 2 * self.padding), dp(14))


def _build_hue_texture():
    tex = Texture.create(size=(360, 1), colorfmt="rgb")
    buf = bytearray()
    for i in range(360):
        r, g, b = colorsys.hsv_to_rgb(i / 360, 1, 1)
        buf += bytes((int(r * 255), int(g * 255), int(b * 255)))
    tex.blit_buffer(bytes(buf), colorfmt="rgb", bufferfmt="ubyte")
    return tex


# --------------------------------------------------------------------- UI
KV = """
#:import dp kivy.metrics.dp
#:import get_color_from_hex kivy.utils.get_color_from_hex
#:set CARD (0.07, 0.11, 0.21, 1)
#:set ACCENT (0.42, 0.39, 1, 1)
#:set MUTED (0.6, 0.66, 0.82, 1)

<WrapLabel@Label>:
    text_size: self.width, None
    size_hint_y: None
    height: self.texture_size[1]
    halign: 'left'
    valign: 'top'

<NavButton@Button>:
    background_normal: ''
    background_down: ''
    background_color: 0, 0, 0, 0
    font_size: '13sp'

<Card>:
    radius: [dp(18)]
    canvas.before:
        Color:
            rgba: self.bg
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: self.radius

<PillButton>:
    background_normal: ''
    background_down: ''
    background_color: 0, 0, 0, 0
    bold: True
    font_size: '15sp'
    canvas.before:
        Color:
            rgba: self.bg
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [self.height / 2]
        Color:
            rgba: self.outline
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, self.height / 2)
            width: 1.2

<Dot>:
    canvas:
        Color:
            rgba: self.rgba
        Ellipse:
            pos: self.center_x - min(self.size) / 2, self.center_y - min(self.size) / 2
            size: min(self.size), min(self.size)

<Chip>:
    canvas:
        Color:
            rgba: self.rgba
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(8)]

<Swatch>:
    orientation: 'vertical'
    spacing: dp(6)
    Widget:
        canvas:
            Color:
                rgba: get_color_from_hex(root.hex_text)
            RoundedRectangle:
                pos: self.pos
                size: self.size
                radius: [dp(10)]
            Color:
                rgba: (1, 1, 1, 1) if root.locked else (0, 0, 0, 0)
            Line:
                rounded_rectangle: (self.x, self.y, self.width, self.height, dp(10))
                width: dp(2)
    Label:
        text: root.hex_text
        size_hint_y: None
        height: dp(18)
        font_size: '11sp'
        color: MUTED
    PillButton:
        text: 'Locked' if root.locked else 'Lock'
        font_size: '11sp'
        bold: False
        size_hint_y: None
        height: dp(26) if root.lockable else 0
        opacity: 1 if root.lockable else 0
        disabled: not root.lockable
        bg: ACCENT if root.locked else (0, 0, 0, 0)
        outline: (0, 0, 0, 0) if root.locked else (1, 1, 1, .3)
        on_release: app.toggle_lock(root.index)

<TheoryCard>:
    size_hint_y: None
    height: dp(88)
    padding: dp(14)
    spacing: dp(14)
    GridLayout:
        id: dots
        cols: 3
        size_hint_x: None
        width: dp(72)
        spacing: dp(4)
    BoxLayout:
        orientation: 'vertical'
        spacing: dp(2)
        Label:
            text: root.title
            bold: True
            font_size: '15sp'
            size_hint_y: None
            height: dp(24)
            halign: 'left'
            text_size: self.size
            valign: 'middle'
        Label:
            text: root.desc
            font_size: '12sp'
            color: MUTED
            halign: 'left'
            valign: 'top'
            text_size: self.size
    Label:
        text: '>'
        size_hint_x: None
        width: dp(16)
        color: MUTED

<SavedCard>:
    orientation: 'vertical'
    size_hint_y: None
    height: dp(132)
    padding: dp(14)
    spacing: dp(10)
    Label:
        text: root.title
        bold: True
        size_hint_y: None
        height: dp(20)
        halign: 'left'
        text_size: self.size
    BoxLayout:
        id: chips
        spacing: dp(5)
    BoxLayout:
        size_hint_y: None
        height: dp(34)
        spacing: dp(10)
        PillButton:
            text: 'Open'
            on_release: app.open_saved(root.index)
        PillButton:
            text: 'Delete'
            bg: 0, 0, 0, 0
            outline: 1, 1, 1, .3
            on_release: app.delete_saved(root.index)

<HomeScreen>:
    ScrollView:
        do_scroll_x: False
        BoxLayout:
            orientation: 'vertical'
            size_hint_y: None
            height: self.minimum_height
            padding: dp(20)
            spacing: dp(16)
            Label:
                text: 'PaletteCraft'
                font_size: '28sp'
                bold: True
                size_hint_y: None
                height: dp(48)
                halign: 'left'
                text_size: self.size
                valign: 'middle'
            WrapLabel:
                text: 'Turn one color into endless possibilities'
                color: MUTED
            Card:
                orientation: 'vertical'
                size_hint_y: None
                height: self.minimum_height
                padding: dp(16)
                spacing: dp(12)
                Label:
                    text: 'Start with a color'
                    bold: True
                    size_hint_y: None
                    height: dp(22)
                    halign: 'left'
                    text_size: self.size
                WrapLabel:
                    text: 'Pick a color or enter a hex code'
                    color: MUTED
                    font_size: '12sp'
                BoxLayout:
                    size_hint_y: None
                    height: dp(60)
                    spacing: dp(14)
                    Dot:
                        size_hint: None, None
                        size: dp(60), dp(60)
                        rgba: get_color_from_hex(app.base_hex)
                    TextInput:
                        id: hex_input
                        multiline: False
                        write_tab: False
                        font_size: '17sp'
                        background_normal: ''
                        background_active: ''
                        background_color: 0.11, 0.16, 0.3, 1
                        foreground_color: 1, 1, 1, 1
                        cursor_color: ACCENT
                        padding: [dp(14), max(0, (self.height - self.line_height) / 2)]
                        on_text_validate: app.on_hex(self.text)
                        on_focus: if not self.focus: app.on_hex(self.text)
                BoxLayout:
                    orientation: 'vertical'
                    size_hint_y: None
                    height: self.minimum_height
                    spacing: dp(2)
                    BoxLayout:
                        size_hint_y: None
                        height: dp(34)
                        spacing: dp(10)
                        Label:
                            text: 'Hue'
                            font_size: '12sp'
                            color: MUTED
                            size_hint_x: None
                            width: dp(78)
                            halign: 'left'
                            text_size: self.size
                            valign: 'middle'
                        HueSlider:
                            id: hue_slider
                            min: 0
                            max: 360
                            value_track: False
                            cursor_size: dp(26), dp(26)
                            background_width: 0
                            on_value: app.on_sliders()
                    BoxLayout:
                        size_hint_y: None
                        height: dp(34)
                        spacing: dp(10)
                        Label:
                            text: 'Saturation'
                            font_size: '12sp'
                            color: MUTED
                            size_hint_x: None
                            width: dp(78)
                            halign: 'left'
                            text_size: self.size
                            valign: 'middle'
                        Slider:
                            id: sat_slider
                            min: 0
                            max: 1
                            value_track: True
                            value_track_color: ACCENT
                            cursor_size: dp(26), dp(26)
                            on_value: app.on_sliders()
                    BoxLayout:
                        size_hint_y: None
                        height: dp(34)
                        spacing: dp(10)
                        Label:
                            text: 'Brightness'
                            font_size: '12sp'
                            color: MUTED
                            size_hint_x: None
                            width: dp(78)
                            halign: 'left'
                            text_size: self.size
                            valign: 'middle'
                        Slider:
                            id: bri_slider
                            min: 0.2
                            max: 1
                            value_track: True
                            value_track_color: ACCENT
                            cursor_size: dp(26), dp(26)
                            on_value: app.on_sliders()
                PillButton:
                    text: 'Generate Palette'
                    size_hint_y: None
                    height: dp(52)
                    on_release: app.goto('theories')
            PillButton:
                text: 'Surprise me (random)'
                size_hint_y: None
                height: dp(52)
                bg: 0, 0, 0, 0
                outline: ACCENT
                on_release: app.surprise()
            Label:
                text: 'Quick Picks'
                bold: True
                size_hint_y: None
                height: dp(24)
                halign: 'left'
                text_size: self.size
            BoxLayout:
                id: quick
                size_hint_y: None
                height: dp(44)
                spacing: dp(6)

<TheoryScreen>:
    on_pre_enter: app.refresh_theories()
    BoxLayout:
        orientation: 'vertical'
        padding: dp(20), dp(16), dp(20), 0
        spacing: dp(10)
        BoxLayout:
            size_hint_y: None
            height: dp(44)
            NavButton:
                text: '<'
                font_size: '22sp'
                size_hint_x: None
                width: dp(40)
                on_release: app.goto('home')
            Label:
                text: 'Choose a Color Theory'
                font_size: '19sp'
                halign: 'left'
                text_size: self.size
                valign: 'middle'
        WrapLabel:
            text: 'Select how you want your palette to be generated'
            color: MUTED
            font_size: '13sp'
        ScrollView:
            do_scroll_x: False
            BoxLayout:
                id: theory_list
                orientation: 'vertical'
                size_hint_y: None
                height: self.minimum_height
                spacing: dp(12)
                padding: 0, dp(4), 0, dp(12)

<ResultScreen>:
    BoxLayout:
        orientation: 'vertical'
        padding: dp(20), dp(16)
        spacing: dp(12)
        BoxLayout:
            size_hint_y: None
            height: dp(44)
            NavButton:
                text: '<'
                font_size: '22sp'
                size_hint_x: None
                width: dp(40)
                on_release: app.back_from_result()
            Label:
                id: title
                font_size: '19sp'
                halign: 'left'
                text_size: self.size
                valign: 'middle'
            NavButton:
                text: 'Shuffle'
                font_size: '15sp'
                bold: True
                color: ACCENT
                size_hint_x: None
                width: dp(80)
                on_release: app.shuffle()
        BoxLayout:
            id: strip
            size_hint_y: None
            height: dp(165)
            spacing: dp(6)
        WrapLabel:
            id: hint
            text: 'Tap a color to copy its hex code'
            color: MUTED
            font_size: '12sp'
        Label:
            id: full_label
            text: 'Full Palette'
            bold: True
            size_hint_y: None
            height: dp(24)
            halign: 'left'
            text_size: self.size
        BoxLayout:
            id: full_row
            size_hint_y: None
            height: dp(90)
            spacing: dp(6)
        Card:
            orientation: 'vertical'
            size_hint_y: None
            height: dp(100)
            padding: dp(14)
            spacing: dp(4)
            Label:
                id: info_title
                bold: True
                size_hint_y: None
                height: dp(22)
                halign: 'left'
                text_size: self.size
            WrapLabel:
                id: info_text
                color: MUTED
                font_size: '13sp'
        Widget:
        BoxLayout:
            size_hint_y: None
            height: dp(52)
            spacing: dp(12)
            PillButton:
                text: 'Edit'
                bg: 0, 0, 0, 0
                outline: 1, 1, 1, .35
                on_release: app.goto('home')
            PillButton:
                id: save_btn
                text: 'Save'
                on_release: app.toggle_save()

<SavedScreen>:
    on_pre_enter: app.refresh_saved()
    BoxLayout:
        orientation: 'vertical'
        padding: dp(20), dp(16), dp(20), 0
        spacing: dp(10)
        Label:
            text: 'Saved Palettes'
            font_size: '22sp'
            bold: True
            size_hint_y: None
            height: dp(44)
            halign: 'left'
            text_size: self.size
            valign: 'middle'
        ScrollView:
            do_scroll_x: False
            BoxLayout:
                id: saved_list
                orientation: 'vertical'
                size_hint_y: None
                height: self.minimum_height
                spacing: dp(12)
                padding: 0, dp(4), 0, dp(12)

BoxLayout:
    orientation: 'vertical'
    ScreenManager:
        id: sm
        on_current: app.screen_name = 'theories' if self.current == 'result' else self.current
        HomeScreen:
            name: 'home'
        TheoryScreen:
            name: 'theories'
        ResultScreen:
            name: 'result'
        SavedScreen:
            name: 'saved'
    BoxLayout:
        size_hint_y: None
        height: dp(56)
        canvas.before:
            Color:
                rgba: CARD
            Rectangle:
                pos: self.pos
                size: self.size
        NavButton:
            text: 'Home'
            color: ACCENT if app.screen_name == 'home' else MUTED
            on_release: app.goto('home')
        NavButton:
            text: 'Palettes'
            color: ACCENT if app.screen_name == 'theories' else MUTED
            on_release: app.goto('theories')
        NavButton:
            text: 'Saved'
            color: ACCENT if app.screen_name == 'saved' else MUTED
            on_release: app.goto('saved')
"""


# -------------------------------------------------------------------- app
class PaletteCraft(App):
    base_hex = StringProperty("#7B61FF")
    theory_key = StringProperty("complementary")
    screen_name = StringProperty("home")
    hue_texture = ObjectProperty(None)

    def build(self):
        self.title = "PaletteCraft"
        self.palette = None
        self.random_mode = False
        self.locked = set()
        self._sync = False
        self._ready = False
        self.saved = self._load()
        return Builder.load_string(KV)

    def on_start(self):
        self.sm = self.root.ids.sm
        self.home = self.sm.get_screen("home")
        for hexcode in QUICK_PICKS:
            dot = QuickDot(rgba=get_color_from_hex(hexcode))
            dot.bind(on_release=lambda w, c=hexcode: self.set_base(c))
            self.home.ids.quick.add_widget(dot)
        self._ready = True
        self.set_base(self.base_hex)
        Window.bind(on_keyboard=self._on_key)

    # ---- navigation
    def goto(self, name):
        self.sm.current = name

    def _on_key(self, window, key, *args):
        if key == 27:  # Android back button / Esc
            if self.sm.current == "result":
                self.back_from_result()
            elif self.sm.current != "home":
                self.goto("home")
            else:
                return False
            return True
        return False

    # ---- start color
    def set_base(self, hexcode, from_sliders=False):
        hexcode = normalize_hex(hexcode)
        self.base_hex = hexcode
        h, s, v = hex_to_hsv(hexcode)
        ids = self.home.ids
        if not from_sliders:
            self._sync = True
            ids.hue_slider.value = h * 360
            ids.sat_slider.value = s
            ids.bri_slider.value = max(0.2, v)
            self._sync = False
        ids.hex_input.text = hexcode

    def on_hex(self, text):
        if not self._ready:
            return
        try:
            self.set_base(text)
        except ValueError:
            self.home.ids.hex_input.text = self.base_hex  # revert bad input

    def on_sliders(self):
        if not self._ready or self._sync:
            return
        ids = self.home.ids
        self.set_base(hsv_to_hex(ids.hue_slider.value / 360,
                                 ids.sat_slider.value,
                                 ids.bri_slider.value), from_sliders=True)

    # ---- theory list
    def refresh_theories(self):
        box = self.sm.get_screen("theories").ids.theory_list
        box.clear_widgets()
        for key in THEORY_ORDER:
            info = THEORIES[key]
            card = TheoryCard(key=key, title=info["title"], desc=info["desc"])
            colors = generate(self.base_hex, key)["key"]
            card.ids.dots.cols = min(3, len(colors))
            for c in colors:
                card.ids.dots.add_widget(
                    Dot(rgba=get_color_from_hex(c), size_hint=(1, 1)))
            card.bind(on_release=lambda w: self.open_theory(w.key))
            box.add_widget(card)

    def open_theory(self, key):
        self.random_mode = False
        self.theory_key = key
        self.show_result()

    def back_from_result(self):
        self.goto("home" if self.random_mode else "theories")

    # ---- random generation
    def _roll(self):
        self.set_base(random_base())
        self.theory_key = random.choice(THEORY_ORDER)

    def surprise(self):
        """Random mode: random color + random theory, always 5 colors."""
        self.random_mode = True
        self._roll()
        self.show_result()

    def shuffle(self):
        """Roll again. Random mode re-rolls everything; otherwise only the
        color changes and the chosen theory stays."""
        if self.locked and self.palette:
            colors = self.palette["full"] if self.random_mode \
                else self.palette["key"]
            if len(self.locked) >= len(colors):
                self.sm.get_screen("result").ids.hint.text = \
                    "Everything is locked. Unlock a color to shuffle."
                return
            if self.random_mode:
                self.theory_key = random.choice(THEORY_ORDER)
                pal = reshuffle_full(colors, self.locked, self.theory_key)
            else:
                pal = reshuffle_keys(colors, self.locked, self.theory_key)
            self.set_base(pal["base"])
            self.show_result(pal, keep_locks=True)
            return
        if self.random_mode:
            self._roll()
        else:
            self.set_base(random_base())
        self.show_result()

    # ---- result screen
    def show_result(self, palette=None, keep_locks=False):
        if not keep_locks:
            self.locked = set()
        self.palette = palette or generate(self.base_hex, self.theory_key)
        self.palette["random"] = self.random_mode
        scr = self.sm.get_screen("result")
        ids = scr.ids
        info = THEORIES[self.theory_key]
        ids.hint.text = ("Tap a color to copy it. Lock the ones you love, "
                         "then Shuffle.")
        if self.random_mode:
            ids.title.text = "Random Palette"
            ids.info_title.text = "Random mix"
            ids.info_text.text = ("A surprise palette built from a random "
                                  "color and a random color theory. "
                                  "Hit Shuffle until you love it.")
            self._fill(ids.strip, self.palette["full"], lockable=True)
            ids.strip.height = dp(290)
            ids.full_label.height = 0
            ids.full_label.opacity = 0
            ids.full_row.height = 0
            ids.full_row.opacity = 0
            ids.full_row.clear_widgets()
        else:
            ids.title.text = info["title"] + " Palette"
            ids.info_title.text = info["info_title"]
            ids.info_text.text = info["info"]
            self._fill(ids.strip, self.palette["key"], lockable=True)
            self._fill(ids.full_row, self.palette["full"])
            ids.strip.height = dp(165)
            ids.full_label.height = dp(24)
            ids.full_label.opacity = 1
            ids.full_row.height = dp(90)
            ids.full_row.opacity = 1
        self._update_save_btn()
        self.sm.current = "result"

    def _fill(self, box, colors, lockable=False):
        box.clear_widgets()
        for i, c in enumerate(colors):
            sw = Swatch(hex_text=c, index=i, lockable=lockable,
                        locked=lockable and i in self.locked)
            sw.bind(on_release=lambda w: self.copy_hex(w.hex_text))
            box.add_widget(sw)

    def toggle_lock(self, index):
        if index in self.locked:
            self.locked.discard(index)
        else:
            self.locked.add(index)
        ids = self.sm.get_screen("result").ids
        for box in (ids.strip, ids.full_row):
            for sw in box.children:
                if sw.lockable and sw.index == index:
                    sw.locked = index in self.locked

    def copy_hex(self, hexcode):
        Clipboard.copy(hexcode)
        self.sm.get_screen("result").ids.hint.text = "Copied " + hexcode

    # ---- saving
    def _store_path(self):
        return os.path.join(self.user_data_dir, "saved.json")

    def _load(self):
        try:
            with open(self._store_path(), "r") as f:
                return json.load(f)
        except (OSError, ValueError):
            return []

    def _store(self):
        try:
            with open(self._store_path(), "w") as f:
                json.dump(self.saved, f)
        except OSError:
            pass

    def _saved_index(self):
        p = self.palette
        for i, s in enumerate(self.saved):
            if s["full"] == p["full"] and s["theory"] == p["theory"]:
                return i
        return -1

    def _update_save_btn(self):
        btn = self.sm.get_screen("result").ids.save_btn
        btn.text = "Saved" if self._saved_index() >= 0 else "Save"

    def toggle_save(self):
        if self.palette is None:
            return
        i = self._saved_index()
        if i >= 0:
            self.saved.pop(i)
        else:
            self.saved.insert(0, dict(self.palette))
        self._store()
        self._update_save_btn()

    def refresh_saved(self):
        box = self.sm.get_screen("saved").ids.saved_list
        box.clear_widgets()
        if not self.saved:
            from kivy.uix.label import Label
            box.add_widget(Label(
                text="Nothing saved yet.\nGenerate a palette and hit Save.",
                color=(0.6, 0.66, 0.82, 1), halign="center",
                size_hint_y=None, height=120))
            return
        for i, s in enumerate(self.saved):
            name = "Random" if s.get("random") else THEORIES[s["theory"]]["title"]
            card = SavedCard(index=i, title="%s  -  %s" % (name, s["base"]))
            for c in s["full"]:
                card.ids.chips.add_widget(Chip(rgba=get_color_from_hex(c)))
            box.add_widget(card)

    def open_saved(self, index):
        s = self.saved[index]
        self.random_mode = bool(s.get("random"))
        self.theory_key = s["theory"]
        self.set_base(s["base"])
        self.show_result()

    def delete_saved(self, index):
        self.saved.pop(index)
        self._store()
        self.refresh_saved()


if __name__ == "__main__":
    PaletteCraft().run()
