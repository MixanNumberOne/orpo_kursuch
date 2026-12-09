#!/usr/bin/env python3
"""Рисует UML-диаграмму вариантов использования: use-case.svg и use-case.png."""

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
FONT_DIR = Path("/usr/share/fonts/truetype/liberation")
REGULAR = str(FONT_DIR / "LiberationSans-Regular.ttf")
BOLD = str(FONT_DIR / "LiberationSans-Bold.ttf")
ITALIC = str(FONT_DIR / "LiberationSans-Italic.ttf")

GUEST = [
    ["Зарегистрироваться"],
    ["Войти в систему"],
    ["Нарисовать стены", "и пол"],
    ["Стереть клетку"],
    ["Создать новую карту"],
    ["Экспортировать", "карту в PNG"],
    ["Просмотреть галерею"],
    ["Открыть публичную", "карту"],
    ["Открыть карту", "по ссылке"],
]
USER = [
    ["Выйти из системы"],
    ["Сохранить карту"],
    ["Сгенерировать", "подземелье"],
    ["Выбрать объект"],
    ["Разместить объект"],
    ["Настроить сетку"],
    ["Отменить действие"],
    ["Повторить действие"],
    ["Открыть свои карты"],
    ["Создать папку"],
    ["Переименовать папку"],
    ["Удалить папку"],
    ["Поместить карту", "в папку"],
    ["Назначить теги"],
    ["Скопировать карту"],
    ["Удалить свою карту"],
    ["Опубликовать карту"],
    ["Поделиться ссылкой"],
    ["Экспортировать карту", "в PNG 2×, 4× и JPG"],
    ["Сменить логин"],
    ["Сменить почту"],
    ["Сменить пароль"],
    ["Оценить карту"],
    ["Снять оценку"],
    ["Оставить комментарий"],
    ["Удалить свой", "комментарий"],
]
ADMIN = [
    ["Открыть панель", "администратора"],
    ["Создать тег"],
    ["Удалить тег"],
    ["Скрыть карту", "из галереи"],
    ["Удалить комментарий"],
    ["Удалить пользователя"],
]


def chunks(items, size):
    return [items[i:i + size] for i in range(0, len(items), size)]


def esc(text):
    return text.replace("&", "&amp;").replace("<", "&lt;")


class Scene:
    def __init__(self):
        self.ops = []
        self.font = ImageFont.truetype(REGULAR, 14)
        self.bold14 = ImageFont.truetype(BOLD, 14)
        self.bold15 = ImageFont.truetype(BOLD, 15)
        self.bold16 = ImageFont.truetype(BOLD, 16)
        self.bold22 = ImageFont.truetype(BOLD, 22)
        self.italic = ImageFont.truetype(ITALIC, 13)

    def width(self, text, font):
        return font.getlength(text)

    def line(self, x1, y1, x2, y2, width=1.4, dash=None):
        self.ops.append(("line", x1, y1, x2, y2, width, dash))

    def rect(self, x, y, w, h, width=1.6, dash=None):
        self.ops.append(("rect", x, y, w, h, width, dash))

    def fill_rect(self, x, y, w, h):
        self.ops.append(("fill_rect", x, y, w, h))

    def ellipse(self, cx, cy, rx, ry):
        self.ops.append(("ellipse", cx, cy, rx, ry))

    def circle(self, cx, cy, r):
        self.ops.append(("circle", cx, cy, r))

    def polygon(self, points, fill="#fff"):
        self.ops.append(("polygon", points, fill))

    def text(self, x, y, value, font, anchor="mm"):
        self.ops.append(("text", x, y, value, font, anchor))

    def measure_case(self, lines):
        widest = max(self.width(line, self.font) for line in lines)
        rx = widest / 2 + 12
        ry = 36 if len(lines) > 1 else 20
        return rx, ry


def layout(scene, bands_src=None):
    if bands_src is None:
        bands_src = [
            ("Гость", GUEST),
            ("Пользователь", USER),
            ("Администратор", ADMIN),
        ]
    prepared = []
    for actor_name, cases in bands_src:
        drawn = []
        max_rx = 0
        for lines in cases:
            rx, ry = scene.measure_case(lines)
            max_rx = max(max_rx, rx)
            drawn.append({"lines": lines, "name": " ".join(lines), "rx": rx, "ry": ry})
        prepared.append((actor_name, drawn, max_rx))

    actor_y = 96
    gap_band = 100
    x = 78
    bands = []
    placed = {}
    content_bottom = actor_y
    for actor_name, drawn, max_rx in prepared:
        bus_x = x + 8
        left_edge = bus_x + 28
        top = actor_y + 96
        for item in drawn:
            item["cx"] = left_edge + item["rx"]
            item["cy"] = top + item["ry"]
            placed[item["name"]] = item
            top = item["cy"] + item["ry"] + 10
        bottom = top - 10
        bands.append({
            "actor": actor_name,
            "actor_x": bus_x,
            "actor_y": actor_y,
            "bus_x": bus_x,
            "bottom": bottom,
            "cases": drawn,
        })
        content_bottom = max(content_bottom, bottom)
        x = left_edge + max_rx * 2 + gap_band

    return {
        "width": x - gap_band + 24,
        "bottom": content_bottom,
        "bands": bands,
        "placed": placed,
    }


def draw(scene, geom, extensions=None):
    arrows = []
    for band in geom["bands"]:
        cases = band["cases"]
        bus_x = band["bus_x"]
        joints = [item["cy"] for item in cases]
        first = min(joints)
        scene.line(bus_x, first, bus_x, max(joints), width=1.3)
        feet = band["actor_y"] + 36
        scene.line(bus_x, feet, bus_x, first - 16, width=1.3)
        arrows.append((bus_x, first - 2, 0, 1))
        for item in cases:
            tip_x = item["cx"] - item["rx"]
            scene.line(bus_x, item["cy"], tip_x - 14, item["cy"], width=1.3)
            arrows.append((tip_x, item["cy"], 1, 0))

    for band in geom["bands"]:
        for item in band["cases"]:
            scene.ellipse(item["cx"], item["cy"], item["rx"], item["ry"])
            if len(item["lines"]) == 1:
                ys = [item["cy"]]
            else:
                ys = [item["cy"] - 11, item["cy"] + 11]
            for line, ty in zip(item["lines"], ys):
                scene.text(item["cx"], ty, line, scene.font, "mm")

    for x, y, dx, dy in arrows:
        arrow(scene, x, y, dx, dy)

    for source_name, target_name in extensions or ():
        extend(scene, geom["placed"][source_name], geom["placed"][target_name])

    for index, band in enumerate(geom["bands"]):
        actor(scene, band["actor_x"], band["actor_y"], band["actor"])
        if index:
            parent = geom["bands"][index - 1]
            generalization(scene, parent["actor_x"], band["actor_x"], band["actor_y"] - 4)

    return geom["bottom"] + 16


def actor(scene, x, y, name):
    scene.circle(x, y - 30, 12)
    scene.line(x, y - 18, x, y + 16, width=1.7)
    scene.line(x - 16, y - 4, x + 16, y - 4, width=1.7)
    scene.line(x, y + 16, x - 14, y + 36, width=1.7)
    scene.line(x, y + 16, x + 14, y + 36, width=1.7)
    scene.text(x, y + 54, name, scene.bold15, "mm")


def generalization(scene, parent_x, child_x, y):
    tip = parent_x + 20
    scene.line(child_x - 18, y, tip + 14, y, width=1.4)
    scene.polygon([
        (tip, y),
        (tip + 14, y - 6),
        (tip + 14, y + 6),
    ], fill="#fff")


def extend(scene, source, target):
    if abs(source["cy"] - target["cy"]) < 8:
        y = source["cy"]
        if source["cx"] < target["cx"]:
            x1 = source["cx"] + source["rx"] + 2
            x2 = target["cx"] - target["rx"] - 2
            direction = 1
        else:
            x1 = source["cx"] - source["rx"] - 2
            x2 = target["cx"] + target["rx"] + 2
            direction = -1
        scene.line(x1, y, x2, y, width=1.3, dash=(6, 4))
        arrow(scene, x2, y, direction, 0)
        label(scene, (x1 + x2) / 2, y - 16, "«extend»")
        return

    x = max(source["cx"] + source["rx"], target["cx"] + target["rx"]) + 18
    scene.line(source["cx"] + source["rx"], source["cy"], x, source["cy"], width=1.3, dash=(6, 4))
    scene.line(x, source["cy"], x, target["cy"], width=1.3, dash=(6, 4))
    scene.line(x, target["cy"], target["cx"] + target["rx"] + 2, target["cy"], width=1.3, dash=(6, 4))
    arrow(scene, target["cx"] + target["rx"] + 2, target["cy"], -1, 0)
    label(scene, x + 36, (source["cy"] + target["cy"]) / 2, "«extend»")


def label(scene, x, y, value):
    pad_x, pad_y = 4, 2
    width = scene.width(value, scene.italic)
    scene.fill_rect(x - width / 2 - pad_x, y - 8 - pad_y, width + pad_x * 2, 16 + pad_y * 2)
    scene.text(x, y, value, scene.italic, "mm")


def arrow(scene, x, y, dx, dy):
    length = 13
    spread = 5.5
    if dx:
        sign = 1 if dx > 0 else -1
        scene.polygon([
            (x, y),
            (x - length * sign, y - spread),
            (x - length * sign, y + spread),
        ], fill="#111")
    else:
        sign = 1 if dy > 0 else -1
        scene.polygon([
            (x, y),
            (x - spread, y - length * sign),
            (x + spread, y - length * sign),
        ], fill="#111")


def write_svg(scene, width, height, stem="use-case"):
    fonts = {
        id(scene.font): (14, "normal", "normal"),
        id(scene.bold14): (14, "700", "normal"),
        id(scene.bold15): (15, "700", "normal"),
        id(scene.bold16): (16, "700", "normal"),
        id(scene.bold22): (22, "700", "normal"),
        id(scene.italic): (13, "normal", "italic"),
    }
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fff"/>',
    ]
    for op in scene.ops:
        kind = op[0]
        if kind == "line":
            _k, x1, y1, x2, y2, stroke, dash = op
            extra = f' stroke-dasharray="{dash[0]} {dash[1]}"' if dash else ""
            parts.append(
                f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                f'stroke="#111" stroke-width="{stroke}" fill="none"{extra}/>'
            )
        elif kind == "rect":
            _k, x, y, w, h, stroke, dash = op
            extra = f' stroke-dasharray="{dash[0]} {dash[1]}"' if dash else ""
            parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
                f'fill="none" stroke="#111" stroke-width="{stroke}"{extra}/>'
            )
        elif kind == "fill_rect":
            _k, x, y, w, h = op
            parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="#fff" stroke="none"/>'
            )
        elif kind == "ellipse":
            _k, cx, cy, rx, ry = op
            parts.append(
                f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
                f'fill="#fff" stroke="#111" stroke-width="1.5"/>'
            )
        elif kind == "circle":
            _k, cx, cy, r = op
            parts.append(
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#fff" stroke="#111" stroke-width="1.6"/>'
            )
        elif kind == "polygon":
            _k, points, fill = op
            pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
            parts.append(f'<polygon points="{pts}" fill="{fill}" stroke="#111" stroke-width="1.3"/>')
        elif kind == "text":
            _k, x, y, value, font, anchor = op
            size, weight, style = fonts[id(font)]
            svg_anchor = {"mm": "middle", "lm": "start"}[anchor]
            baseline = "middle" if anchor == "mm" else "middle"
            parts.append(
                f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{svg_anchor}" dominant-baseline="{baseline}" '
                f'font-family="Liberation Sans, sans-serif" font-size="{size}" font-weight="{weight}" '
                f'font-style="{style}" fill="#111">{esc(value)}</text>'
            )
    parts.append("</svg>")
    path = ROOT / f"{stem}.svg"
    path.write_text("\n".join(parts), encoding="utf-8")
    return path


def write_png(scene, width, height, scale=2, stem="use-case"):
    image = Image.new("RGB", (math.ceil(width * scale), math.ceil(height * scale)), "white")
    draw = ImageDraw.Draw(image)
    fonts = {}

    def scaled_font(font):
        key = id(font)
        if key not in fonts:
            size = font.size
            path = REGULAR
            if font == scene.bold14 or font == scene.bold15 or font == scene.bold16 or font == scene.bold22:
                path = BOLD
            elif font == scene.italic:
                path = ITALIC
            fonts[key] = ImageFont.truetype(path, size * scale)
        return fonts[key]

    def S(value):
        return value * scale

    def dashed(x1, y1, x2, y2, dash, width_px):
        length = math.hypot(x2 - x1, y2 - y1) or 1
        ux, uy = (x2 - x1) / length, (y2 - y1) / length
        step = (dash[0] + dash[1]) * scale
        pos = 0
        while pos < length:
            end = min(pos + dash[0] * scale, length)
            draw.line(
                [(x1 + ux * pos, y1 + uy * pos), (x1 + ux * end, y1 + uy * end)],
                fill="black", width=max(1, round(width_px * scale)),
            )
            pos += step

    for op in scene.ops:
        kind = op[0]
        if kind == "line":
            _k, x1, y1, x2, y2, stroke, dash = op
            if dash:
                dashed(S(x1), S(y1), S(x2), S(y2), dash, stroke)
            else:
                draw.line([(S(x1), S(y1)), (S(x2), S(y2))], fill="black", width=max(1, round(stroke * scale)))
        elif kind == "fill_rect":
            _k, x, y, w, h = op
            draw.rectangle((S(x), S(y), S(x + w), S(y + h)), fill="white")
        elif kind == "rect":
            _k, x, y, w, h, stroke, dash = op
            points = [(S(x), S(y)), (S(x + w), S(y)), (S(x + w), S(y + h)), (S(x), S(y + h)), (S(x), S(y))]
            for (ax, ay), (bx, by) in zip(points, points[1:]):
                if dash:
                    dashed(ax, ay, bx, by, dash, stroke)
                else:
                    draw.line([(ax, ay), (bx, by)], fill="black", width=max(1, round(stroke * scale)))
        elif kind == "ellipse":
            _k, cx, cy, rx, ry = op
            draw.ellipse(
                (S(cx - rx), S(cy - ry), S(cx + rx), S(cy + ry)),
                fill="white", outline="black", width=max(2, scale),
            )
        elif kind == "circle":
            _k, cx, cy, r = op
            draw.ellipse(
                (S(cx - r), S(cy - r), S(cx + r), S(cy + r)),
                fill="white", outline="black", width=max(2, scale),
            )
        elif kind == "polygon":
            _k, points, fill = op
            draw.polygon([(S(x), S(y)) for x, y in points], fill=fill, outline="black")
        elif kind == "text":
            _k, x, y, value, font, anchor = op
            font = scaled_font(font)
            bbox = draw.textbbox((0, 0), value, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            x, y = S(x), S(y)
            if anchor == "mm":
                draw.text((x - tw / 2, y - th / 2 - bbox[1]), value, font=font, fill="black")
            else:
                draw.text((x, y - th / 2 - bbox[1]), value, font=font, fill="black")
    path = ROOT / f"{stem}.png"
    image.save(path)
    return path


def render(title, bands, stem, extensions=None):
    scene = Scene()
    geom = layout(scene, bands)
    title_width = scene.width(title, scene.bold22) + 48
    geom["width"] = max(geom["width"], title_width)
    scene.text(geom["width"] / 2, 34, title, scene.bold22, "mm")
    height = draw(scene, geom, extensions)
    svg = write_svg(scene, geom["width"], height, stem)
    png = write_png(scene, geom["width"], height, stem=stem)
    print(svg)
    print(png, math.ceil(geom["width"]), math.ceil(height))


def render_parts():
    render(
        "Фронтенд. Редактор карты",
        [
            ("Гость", [
                ["Нарисовать стены", "и пол"],
                ["Стереть клетку"],
                ["Создать новую карту"],
                ["Экспортировать", "карту в PNG"],
                ["Открыть окно входа"],
            ]),
            ("Пользователь", [
                ["Выбрать объект"],
                ["Разместить объект"],
                ["Настроить сетку"],
                ["Отменить действие"],
                ["Повторить действие"],
                ["Сгенерировать", "подземелье"],
                ["Принять сгенерированную", "карту"],
                ["Экспортировать карту", "в PNG 2×, 4× и JPG"],
            ]),
        ],
        "frontend-editor",
    )
    render(
        "Фронтенд. Галерея, карты и кабинет",
        [
            ("Гость", [
                ["Просмотреть галерею"],
                ["Открыть публичную", "карту"],
                ["Открыть карту", "по ссылке"],
            ]),
            ("Пользователь", [
                ["Открыть свои карты"],
                ["Отфильтровать карты", "по папке"],
                ["Отфильтровать карты", "по тегу"],
                ["Открыть кабинет"],
                ["Оценить карту"],
                ["Снять оценку"],
                ["Оставить комментарий"],
                ["Удалить свой", "комментарий"],
            ]),
            ("Администратор", [
                ["Открыть панель", "администратора"],
            ]),
        ],
        "frontend-screens",
        [("Снять оценку", "Оценить карту")],
    )
    render(
        "Бэкенд. Учётные записи",
        [
            ("Гость", [
                ["Зарегистрироваться"],
                ["Войти в систему"],
            ]),
            ("Пользователь", [
                ["Выйти из системы"],
                ["Сменить логин"],
                ["Сменить почту"],
                ["Сменить пароль"],
            ]),
        ],
        "backend-account",
    )
    render(
        "Бэкенд. Карты и папки",
        [
            ("Гость", [
                ["Открыть карту", "по ссылке"],
                ["Получить каталог", "текстур"],
            ]),
            ("Пользователь", [
                ["Сохранить карту"],
                ["Получить список", "своих карт"],
                ["Открыть свою карту"],
                ["Удалить свою карту"],
                ["Скопировать карту"],
                ["Создать папку"],
                ["Переименовать папку"],
                ["Удалить папку"],
                ["Поместить карту", "в папку"],
                ["Назначить теги"],
                ["Опубликовать карту"],
                ["Закрыть публичный", "доступ"],
            ]),
        ],
        "backend-maps",
    )
    render(
        "Бэкенд. Галерея и администрирование",
        [
            ("Гость", [
                ["Получить список", "публичных карт"],
                ["Открыть публичную", "карту"],
            ]),
            ("Пользователь", [
                ["Сохранить оценку"],
                ["Удалить оценку"],
                ["Сохранить комментарий"],
                ["Удалить свой", "комментарий"],
            ]),
            ("Администратор", [
                ["Открыть сводку", "панели"],
                ["Создать тег"],
                ["Удалить тег"],
                ["Скрыть карту", "из галереи"],
                ["Удалить комментарий"],
                ["Удалить пользователя"],
            ]),
        ],
        "backend-gallery",
        [("Удалить оценку", "Сохранить оценку")],
    )


def main():
    render(
        "Диаграмма вариантов использования",
        [("Гость", GUEST), ("Пользователь", USER), ("Администратор", ADMIN)],
        "use-case",
        [("Снять оценку", "Оценить карту")],
    )
    render_parts()


if __name__ == "__main__":
    main()
