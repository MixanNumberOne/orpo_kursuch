#!/usr/bin/env python3
"""Схема базы данных по таблицам из web/db.py.

Таблица assets в интерфейсе не используется и на схему не выносится.
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
FONT_DIR = Path("/usr/share/fonts/truetype/liberation")
REGULAR = str(FONT_DIR / "LiberationSans-Regular.ttf")
BOLD = str(FONT_DIR / "LiberationSans-Bold.ttf")
ITALIC = str(FONT_DIR / "LiberationSans-Italic.ttf")

SCALE = 2


def font(path, size):
    return ImageFont.truetype(path, size * SCALE)


F_NAME = font(BOLD, 15)
F_FIELD = font(REGULAR, 13)
F_MARK = font(BOLD, 11)
F_TITLE = font(BOLD, 20)
F_NOTE = font(ITALIC, 12)
F_LEGEND = font(REGULAR, 13)


def text_width(value, face):
    return face.getlength(value)


class Table:
    def __init__(self, key, fields, note=""):
        self.key = key
        self.fields = fields
        self.note = note
        self.w = 0
        self.h = 0
        self.x = 0
        self.y = 0

    def measure(self, mark_w):
        width = text_width(self.key, F_NAME)
        for _mark, name in self.fields:
            width = max(width, mark_w + text_width(name, F_FIELD))
        if self.note:
            width = max(width, text_width(self.note, F_NOTE) + 4 * SCALE)
        self.w = int(width / SCALE) + 24
        self.h = 36 + 20 * len(self.fields) + (18 if self.note else 0) + 10


def draw_table(draw, table, mark_w):
    x = table.x * SCALE
    y = table.y * SCALE
    w = table.w * SCALE
    h = table.h * SCALE
    draw.rectangle((x, y, x + w, y + h), fill="white", outline="black", width=2 * SCALE)
    cursor = y + 7 * SCALE
    tw = text_width(table.key, F_NAME)
    draw.text((x + (w - tw) / 2, cursor), table.key, font=F_NAME, fill="black")
    cursor += 22 * SCALE
    draw.line((x, cursor, x + w, cursor), fill="black", width=SCALE)
    cursor += 6 * SCALE
    for mark, name in table.fields:
        if mark:
            draw.text((x + 8 * SCALE, cursor + SCALE), mark, font=F_MARK, fill="black")
        draw.text((x + 8 * SCALE + mark_w, cursor), name, font=F_FIELD, fill="black")
        if mark.startswith("PK"):
            nx = x + 8 * SCALE + mark_w
            nw = text_width(name, F_FIELD)
            draw.line((nx, cursor + 16 * SCALE, nx + nw, cursor + 16 * SCALE), fill="black", width=SCALE)
        cursor += 20 * SCALE
    if table.note:
        draw.text((x + 8 * SCALE, cursor), table.note, font=F_NOTE, fill="black")


def edge(table, side, y_abs=None, x_abs=None):
    if side == "left":
        return (table.x, y_abs)
    if side == "right":
        return (table.x + table.w, y_abs)
    if side == "top":
        return (x_abs, table.y)
    return (x_abs, table.y + table.h)


NORMAL = {"left": (-1, 0), "right": (1, 0), "top": (0, -1), "bottom": (0, 1)}
REACH = {"one": 16, "opt_one": 22, "opt_many": 28}


def shift(point, side, distance):
    dx, dy = NORMAL[side]
    return (point[0] + dx * distance, point[1] + dy * distance)


def draw_symbol(draw, point, side, kind):
    x, y = point
    dx, dy = NORMAL[side]
    px, py = -dy, dx
    s = SCALE

    def at(dist, spread=0):
        return (
            (x + dx * dist + px * spread) * s,
            (y + dy * dist + py * spread) * s,
        )

    if kind == "opt_many":
        draw.line((*at(3, -7), *at(13, 0)), fill="black", width=2 * s)
        draw.line((*at(3, 7), *at(13, 0)), fill="black", width=2 * s)
        draw.line((*at(3, 0), *at(13, 0)), fill="black", width=2 * s)
        cx, cy = at(21, 0)
        r = 5 * s
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline="black", width=2 * s)
    elif kind == "opt_one":
        draw.line((*at(3, -7), *at(3, 7)), fill="black", width=2 * s)
        cx, cy = at(14, 0)
        r = 5 * s
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline="black", width=2 * s)
    else:
        draw.line((*at(3, -7), *at(3, 7)), fill="black", width=2 * s)
        draw.line((*at(10, -7), *at(10, 7)), fill="black", width=2 * s)
    return shift(point, side, REACH[kind])


def draw_poly(draw, points):
    scaled = [(p[0] * SCALE, p[1] * SCALE) for p in points]
    draw.line(scaled, fill="black", width=2 * SCALE, joint="curve")


def inside(table, x, y, pad=3):
    return table.x + pad < x < table.x + table.w - pad and table.y + pad < y < table.y + table.h - pad


def hits_table(a, b, tables):
    steps = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
    for i in range(1, steps):
        x = a[0] + (b[0] - a[0]) * i / steps
        y = a[1] + (b[1] - a[1]) * i / steps
        for table in tables:
            if inside(table, x, y):
                return table.key
    return None


def build():
    tables = {
        "users": Table("users", [
            ("PK", "id"),
            ("UQ", "username"),
            ("", "password_hash"),
            ("", "email"),
            ("", "is_admin"),
            ("", "created_at"),
        ]),
        "folders": Table("folders", [
            ("PK", "id"),
            ("FK", "user_id"),
            ("", "name"),
        ]),
        "maps": Table("maps", [
            ("PK", "id"),
            ("FK", "owner_id"),
            ("FK", "folder_id"),
            ("", "name"),
            ("", "data_json"),
            ("", "preview"),
            ("", "is_public"),
            ("UQ", "share_token"),
            ("", "created_at"),
            ("", "updated_at"),
        ]),
        "tags": Table("tags", [
            ("PK", "id"),
            ("FK", "user_id"),
            ("", "name"),
        ], "UQ (user_id, name)"),
        "map_tags": Table("map_tags", [
            ("PK FK", "map_id"),
            ("PK FK", "tag_id"),
        ]),
        "comments": Table("comments", [
            ("PK", "id"),
            ("FK", "map_id"),
            ("FK", "author_id"),
            ("", "text"),
            ("", "created_at"),
        ]),
        "map_votes": Table("map_votes", [
            ("PK FK", "map_id"),
            ("PK FK", "user_id"),
            ("", "value"),
        ], "value: −1 или 1"),
    }
    mark_w = text_width("PK FK", F_MARK) + 8 * SCALE
    for table in tables.values():
        table.measure(mark_w)
    width = max(table.w for table in tables.values())
    for table in tables.values():
        table.w = width

    left = 72
    top = 118
    gap_x = 128
    gap_y = 100
    users, folders, tags = tables["users"], tables["folders"], tables["tags"]
    maps, comments = tables["maps"], tables["comments"]
    votes, links = tables["map_votes"], tables["map_tags"]

    users.x, users.y = left, top
    folders.x, folders.y = left + width + gap_x, top
    tags.x, tags.y = left + 2 * (width + gap_x), top
    row1 = top + users.h + gap_y
    comments.x, comments.y = users.x, row1
    maps.x, maps.y = folders.x, row1
    links.x, links.y = tags.x, row1
    row2 = row1 + maps.h + gap_y
    votes.x, votes.y = maps.x, row2

    legend = [
        "PK — первичный ключ,  FK — внешний ключ,  UQ — уникальное поле",
        "Двойная черта — ровно одна запись, лапка — несколько, круг — связь необязательна",
        "Удаление папки обнуляет maps.folder_id. Остальные внешние ключи удаляются каскадно.",
    ]
    legend_w = max(text_width(line, F_LEGEND) for line in legend) / SCALE
    canvas_w = max(tags.x + width + 48, left + legend_w + 16)
    canvas_h = votes.y + votes.h + 36 + 18 * len(legend)

    image = Image.new("RGB", (int(canvas_w * SCALE), int(canvas_h * SCALE)), "white")
    draw = ImageDraw.Draw(image)
    for table in tables.values():
        draw_table(draw, table, mark_w)

    title = "База данных"
    tw = text_width(title, F_TITLE)
    draw.text(((canvas_w * SCALE - tw) / 2, 14 * SCALE), title, font=F_TITLE, fill="black")

    paths = []

    def relate(src, sside, sx, sy, skind, dst, dside, dx, dy, dkind, bends):
        start = edge(src, sside, sy, sx)
        end = edge(dst, dside, dy, dx)
        a = draw_symbol(draw, start, sside, skind)
        b = draw_symbol(draw, end, dside, dkind)
        points = [a, *bends, b]
        paths.append(points)
        draw_poly(draw, points)

    # users 1 — * folders
    y_folder = folders.y + folders.h * 0.5
    relate(users, "right", None, y_folder, "one", folders, "left", None, y_folder, "opt_many", [])

    # folders 0..1 — * maps, подпись «обнуление»
    x_mid = folders.x + folders.w * 0.5
    relate(folders, "bottom", x_mid, None, "opt_many", maps, "top", x_mid, None, "opt_one", [])
    draw.text(
        ((x_mid + 10) * SCALE, (folders.y + folders.h + 36) * SCALE),
        "обнуление",
        font=F_NOTE,
        fill="black",
    )

    # users 1 — * comments (автор)
    x_user = users.x + users.w * 0.5
    relate(users, "bottom", x_user, None, "opt_many", comments, "top", x_user, None, "one", [])

    # maps 1 — * map_votes
    x_map = maps.x + maps.w * 0.5
    relate(maps, "bottom", x_map, None, "one", votes, "top", x_map, None, "opt_many", [])

    # tags 1 — * map_tags
    x_tag = tags.x + tags.w * 0.5
    relate(tags, "bottom", x_tag, None, "one", links, "top", x_tag, None, "opt_many", [])

    # maps 1 — * comments
    y_comment = comments.y + min(comments.h, maps.h) * 0.62
    relate(comments, "right", None, y_comment, "opt_many", maps, "left", None, y_comment, "one", [])

    # maps 1 — * map_tags
    y_link = links.y + links.h * 0.5
    relate(maps, "right", None, y_link, "one", links, "left", None, y_link, "opt_many", [])

    # users * — 1 maps (владелец): коридор слева от folders, вход в левый край maps
    y_owner = folders.y + folders.h + 22
    y_into = maps.y + 32
    channel = users.x + users.w + 46
    relate(
        users, "right", None, y_owner, "opt_many",
        maps, "left", None, y_into, "one",
        [(channel, y_owner), (channel, y_into)],
    )

    # users 1 — * tags по верхнему коридору
    lane = top - 34
    x_drop = tags.x - 40
    y_tag = tags.y + tags.h * 0.5
    x_up = users.x + users.w * 0.5
    relate(
        users, "top", x_up, None, "one",
        tags, "left", None, y_tag, "opt_many",
        [(x_up, lane), (x_drop, lane), (x_drop, y_tag)],
    )

    # users * — 1 map_votes по левому коридору
    gutter = 30
    y_vote = votes.y + votes.h * 0.55
    x_side = users.x + 28
    relate(
        users, "left", None, users.y + users.h * 0.42, "opt_many",
        votes, "left", None, y_vote, "one",
        [(gutter, users.y + users.h * 0.42), (gutter, y_vote), (votes.x - 40, y_vote)],
    )

    for points in paths:
        for a, b in zip(points, points[1:]):
            hit = hits_table(a, b, tables.values())
            if hit:
                print("CROSS", hit, a, b)

    ly = (votes.y + votes.h + 28) * SCALE
    for line in legend:
        draw.text((left * SCALE, ly), line, font=F_LEGEND, fill="black")
        ly += 18 * SCALE
    return image


def main():
    image = build()
    path = ROOT / "db-schema.png"
    image.save(path)
    print(path.name, image.size)


if __name__ == "__main__":
    main()
