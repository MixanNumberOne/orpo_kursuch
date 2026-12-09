#!/usr/bin/env python3
"""Диаграммы классов сервера и клиента по реальному коду."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
FONT_DIR = Path("/usr/share/fonts/truetype/liberation")
REGULAR = str(FONT_DIR / "LiberationSans-Regular.ttf")
BOLD = str(FONT_DIR / "LiberationSans-Bold.ttf")
ITALIC = str(FONT_DIR / "LiberationSans-Italic.ttf")

SCALE = 2


def font(path, size):
    return ImageFont.truetype(path, size)


F_NAME = font(BOLD, 15)
F_STEREO = font(ITALIC, 12)
F_MEMBER = font(REGULAR, 13)
F_TITLE = font(BOLD, 20)
F_LABEL = font(ITALIC, 12)


def text_width(value, face):
    return face.getlength(value)


class Box:
    def __init__(self, key, name, ops, attrs=(), stereo="модуль"):
        self.key = key
        self.name = name
        self.ops = list(ops)
        self.attrs = list(attrs)
        self.stereo = stereo
        self.w = 0
        self.h = 0
        self.x = 0
        self.y = 0

    def measure(self):
        lines = []
        if self.stereo:
            lines.append((f"«{self.stereo}»", F_STEREO))
        lines.append((self.name, F_NAME))
        for attr in self.attrs:
            lines.append((f"+ {attr}", F_MEMBER))
        for op in self.ops:
            lines.append((f"+ {op}", F_MEMBER))
        self.w = max(text_width(text, face) for text, face in lines) + 28
        self.w = max(self.w, 168)
        height = 8
        if self.stereo:
            height += 16
        height += 22
        if self.attrs:
            height += 6 + 17 * len(self.attrs) + 4
        if self.ops:
            height += 6 + 17 * len(self.ops) + 4
        self.h = height


def draw_box(draw, box):
    x, y, w, h = box.x, box.y, box.w, box.h
    draw.rectangle((x, y, x + w, y + h), fill="white", outline="black", width=2)
    cursor = y + 8
    if box.stereo:
        label = f"«{box.stereo}»"
        tw = text_width(label, F_STEREO)
        draw.text((x + (w - tw) / 2, cursor), label, font=F_STEREO, fill="black")
        cursor += 16
    tw = text_width(box.name, F_NAME)
    draw.text((x + (w - tw) / 2, cursor), box.name, font=F_NAME, fill="black")
    cursor += 22
    draw.line((x, cursor, x + w, cursor), fill="black", width=1)
    cursor += 4
    if box.attrs:
        for attr in box.attrs:
            draw.text((x + 10, cursor), f"+ {attr}", font=F_MEMBER, fill="black")
            cursor += 17
        cursor += 4
        draw.line((x, cursor, x + w, cursor), fill="black", width=1)
        cursor += 4
    for op in box.ops:
        draw.text((x + 10, cursor), f"+ {op}", font=F_MEMBER, fill="black")
        cursor += 17


def dashed(draw, x1, y1, x2, y2):
    length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
    if length < 1:
        return
    step = 8
    gap = 5
    dx, dy = (x2 - x1) / length, (y2 - y1) / length
    pos = 0
    while pos < length:
        end = min(pos + step, length)
        draw.line(
            (x1 + dx * pos, y1 + dy * pos, x1 + dx * end, y1 + dy * end),
            fill="black",
            width=2,
        )
        pos += step + gap


def open_arrow(draw, x1, y1, x2, y2):
    import math
    angle = math.atan2(y2 - y1, x2 - x1)
    size = 12
    left = angle + 2.6
    right = angle - 2.6
    draw.line((x2, y2, x2 - size * math.cos(left), y2 - size * math.sin(left)), fill="black", width=2)
    draw.line((x2, y2, x2 - size * math.cos(right), y2 - size * math.sin(right)), fill="black", width=2)


def hollow_triangle(draw, x1, y1, x2, y2):
    import math
    angle = math.atan2(y2 - y1, x2 - x1)
    size = 16
    left = angle + 2.5
    right = angle - 2.5
    p1 = (x2, y2)
    p2 = (x2 - size * math.cos(left), y2 - size * math.sin(left))
    p3 = (x2 - size * math.cos(right), y2 - size * math.sin(right))
    draw.polygon((p1, p2, p3), fill="white", outline="black")


def edge_point(box, side):
    if side == "top":
        return box.x + box.w / 2, box.y
    if side == "bottom":
        return box.x + box.w / 2, box.y + box.h
    if side == "left":
        return box.x, box.y + box.h / 2
    return box.x + box.w, box.y + box.h / 2


def connect(draw, src, dst, kind, src_side, dst_side, label=None):
    x1, y1 = edge_point(src, src_side)
    x2, y2 = edge_point(dst, dst_side)
    if kind == "general":
        import math
        angle = math.atan2(y2 - y1, x2 - x1)
        x2 -= 16 * math.cos(angle)
        y2 -= 16 * math.sin(angle)
        draw.line((x1, y1, x2, y2), fill="black", width=2)
        hollow_triangle(draw, x1, y1, edge_point(dst, dst_side)[0], edge_point(dst, dst_side)[1])
    else:
        dashed(draw, x1, y1, x2, y2)
        open_arrow(draw, x1, y1, x2, y2)
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2 - 16
        tw = text_width(label, F_LABEL)
        draw.rectangle((mx - tw / 2 - 3, my - 2, mx + tw / 2 + 3, my + 16), fill="white")
        draw.text((mx - tw / 2, my), label, font=F_LABEL, fill="black")


def place(rows, gap_x=48, gap_y=46, margin=36, title_h=52):
    boxes = [box for row in rows for box in row if box]
    for box in boxes:
        box.measure()
    cols = max(len(row) for row in rows)
    col_w = [0] * cols
    for row in rows:
        for index, box in enumerate(row):
            if box:
                col_w[index] = max(col_w[index], box.w)
    row_h = []
    for row in rows:
        row_h.append(max((box.h for box in row if box), default=0))
    width = margin * 2 + sum(col_w) + gap_x * (cols - 1)
    height = margin + title_h + sum(row_h) + gap_y * (len(rows) - 1) + margin
    x_cursor = margin
    xs = []
    for w in col_w:
        xs.append(x_cursor)
        x_cursor += w + gap_x
    y = margin + title_h
    for row, rh in zip(rows, row_h):
        for index, box in enumerate(row):
            if not box:
                continue
            box.x = xs[index] + (col_w[index] - box.w) / 2
            box.y = y + (rh - box.h) / 2
        y += rh + gap_y
    return width, height


def render(title, rows, links, stem, gap_x=48):
    width, height = place(rows, gap_x=gap_x)
    image = Image.new("RGB", (int(width * SCALE), int(height * SCALE)), "white")
    draw = ImageDraw.Draw(image)
    draw.setfont = None
    tw = text_width(title, F_TITLE) * SCALE
    title_font = font(BOLD, 20 * SCALE)
    draw.text(((width * SCALE - tw) / 2, 16 * SCALE), title, font=title_font, fill="black")
    # Рисовать в логических координатах через масштабированный холст неудобно:
    # перерисуем на увеличенном изображении, умножив геометрию.
    image = Image.new("RGB", (int(width * SCALE) + 2, int(height * SCALE) + 2), "white")
    draw = ImageDraw.Draw(image)

    def S(value):
        return value * SCALE

    title_font = font(BOLD, 20 * SCALE)
    name_font = font(BOLD, 15 * SCALE)
    stereo_font = font(ITALIC, 12 * SCALE)
    member_font = font(REGULAR, 13 * SCALE)
    label_font = font(ITALIC, 12 * SCALE)
    tw = title_font.getlength(title)
    draw.text(((width * SCALE - tw) / 2, 14 * SCALE), title, font=title_font, fill="black")

    def draw_scaled_box(box):
        x, y, w, h = S(box.x), S(box.y), S(box.w), S(box.h)
        draw.rectangle((x, y, x + w, y + h), fill="white", outline="black", width=max(2, SCALE))
        cursor = y + 8 * SCALE
        if box.stereo:
            label = f"«{box.stereo}»"
            lw = stereo_font.getlength(label)
            draw.text((x + (w - lw) / 2, cursor), label, font=stereo_font, fill="black")
            cursor += 16 * SCALE
        lw = name_font.getlength(box.name)
        draw.text((x + (w - lw) / 2, cursor), box.name, font=name_font, fill="black")
        cursor += 20 * SCALE
        if box.attrs or box.ops:
            draw.line((x, cursor, x + w, cursor), fill="black", width=max(1, SCALE // 2))
            cursor += 5 * SCALE
        if box.attrs:
            for attr in box.attrs:
                draw.text((x + 10 * SCALE, cursor), f"+ {attr}", font=member_font, fill="black")
                cursor += 17 * SCALE
            if box.ops:
                cursor += 3 * SCALE
                draw.line((x, cursor, x + w, cursor), fill="black", width=max(1, SCALE // 2))
                cursor += 5 * SCALE
        for op in box.ops:
            draw.text((x + 10 * SCALE, cursor), f"+ {op}", font=member_font, fill="black")
            cursor += 17 * SCALE

    for row in rows:
        for box in row:
            if box:
                draw_scaled_box(box)

    for link in links:
        src, dst, kind, src_side, dst_side, label = link
        x1, y1 = edge_point(src, src_side)
        x2, y2 = edge_point(dst, dst_side)
        sx1, sy1, sx2, sy2 = S(x1), S(y1), S(x2), S(y2)
        if kind == "general":
            import math
            angle = math.atan2(sy2 - sy1, sx2 - sx1)
            shrink = 14 * SCALE
            line_x = sx2 - shrink * math.cos(angle)
            line_y = sy2 - shrink * math.sin(angle)
            draw.line((sx1, sy1, line_x, line_y), fill="black", width=max(2, SCALE))
            size = 14 * SCALE
            left = angle + 2.5
            right = angle - 2.5
            p1 = (sx2, sy2)
            p2 = (sx2 - size * math.cos(left), sy2 - size * math.sin(left))
            p3 = (sx2 - size * math.cos(right), sy2 - size * math.sin(right))
            draw.polygon((p1, p2, p3), fill="white", outline="black")
        else:
            length = ((sx2 - sx1) ** 2 + (sy2 - sy1) ** 2) ** 0.5
            if length > 1:
                step, gap = 7 * SCALE, 5 * SCALE
                dx, dy = (sx2 - sx1) / length, (sy2 - sy1) / length
                pos = 0
                while pos < length - 10 * SCALE:
                    end = min(pos + step, length - 10 * SCALE)
                    draw.line(
                        (sx1 + dx * pos, sy1 + dy * pos, sx1 + dx * end, sy1 + dy * end),
                        fill="black",
                        width=max(2, SCALE),
                    )
                    pos += step + gap
            import math
            angle = math.atan2(sy2 - sy1, sx2 - sx1)
            size = 11 * SCALE
            left = angle + 2.6
            right = angle - 2.6
            draw.line(
                (sx2, sy2, sx2 - size * math.cos(left), sy2 - size * math.sin(left)),
                fill="black",
                width=max(2, SCALE),
            )
            draw.line(
                (sx2, sy2, sx2 - size * math.cos(right), sy2 - size * math.sin(right)),
                fill="black",
                width=max(2, SCALE),
            )
        if label:
            mx, my = (sx1 + sx2) / 2, (sy1 + sy2) / 2 - 18 * SCALE
            lw = label_font.getlength(label)
            draw.rectangle((mx - lw / 2 - 4, my - 2, mx + lw / 2 + 4, my + 16 * SCALE), fill="white")
            draw.text((mx - lw / 2, my), label, font=label_font, fill="black")

    path = ROOT / f"{stem}.png"
    image.save(path)
    print(path.name, image.size)
    return path


def account():
    routes = Box("routes", "AuthRoutes", ["me()", "register()", "login()", "logout()", "account()"])
    security = Box("security", "Security", ["require_csrf()", "auth_required()", "admin_required()"])
    service = Box(
        "service",
        "AuthService",
        ["register()", "login()", "current()", "change_username()", "change_email()", "change_password()"],
    )
    validation = Box(
        "validation",
        "Validation",
        ["clean_username()", "clean_email()", "clean_password()", "validate_doc()"],
    )
    repo = Box(
        "repo",
        "UsersRepository",
        ["find()", "find_by_name()", "create()", "update_username()", "update_email()", "update_password()"],
    )
    error = Box("error", "ApiError", ["__init__(message, status)"], attrs=["message", "status"], stereo="")
    parent = Box("parent", "Exception", [], stereo="")
    rows = [
        [routes, security],
        [service, validation],
        [repo, error],
        [None, parent],
    ]
    links = [
        (routes, service, "depend", "bottom", "top", None),
        (service, repo, "depend", "bottom", "top", None),
        (routes, security, "depend", "right", "left", None),
        (service, validation, "depend", "right", "left", None),
        (validation, error, "depend", "bottom", "top", None),
        (error, parent, "general", "bottom", "top", None),
    ]
    render("Сервер. Учётные записи", rows, links, "class-account")


def maps():
    library_routes = Box(
        "lr",
        "LibraryRoutes",
        ["list_folders()", "create_folder()", "list_maps()", "update_map()", "duplicate_map()", "set_share()"],
    )
    library_service = Box(
        "ls",
        "LibraryService",
        ["list_folders()", "create_map()", "update_map()", "delete_map()", "duplicate_map()", "set_share()", "create_tag()"],
    )
    library_repo = Box(
        "lrepo",
        "LibraryRepository",
        ["list_maps()", "insert_map()", "update_map()", "delete_map()", "set_public()", "set_tags()"],
    )
    gallery_routes = Box(
        "gr",
        "GalleryRoutes",
        ["list_gallery()", "gallery_map()", "add_comment()", "vote()", "shared_map()"],
    )
    gallery_service = Box(
        "gs",
        "GalleryService",
        ["list_gallery()", "add_comment()", "delete_comment()", "set_vote()", "shared_map()"],
    )
    social_repo = Box(
        "srepo",
        "SocialRepository",
        ["list_gallery()", "add_comment()", "set_vote()", "clear_vote()", "shared_map()"],
    )
    admin_routes = Box(
        "ar",
        "AdminRoutes",
        ["overview()", "hide_map()", "delete_tag()", "delete_comment()", "delete_user()"],
    )
    admin_service = Box(
        "as",
        "AdminService",
        ["overview()", "hide_map()", "delete_tag()", "delete_comment()", "delete_user()"],
    )
    admin_repo = Box(
        "arepo",
        "AdminRepository",
        ["list_users()", "list_maps()", "hide_map()", "delete_tag()", "delete_user()"],
    )
    rows = [
        [library_routes, gallery_routes, admin_routes],
        [library_service, gallery_service, admin_service],
        [library_repo, social_repo, admin_repo],
    ]
    links = []
    for src, dst in (
        (library_routes, library_service),
        (library_service, library_repo),
        (gallery_routes, gallery_service),
        (gallery_service, social_repo),
        (admin_routes, admin_service),
        (admin_service, admin_repo),
    ):
        links.append((src, dst, "depend", "bottom", "top", None))
    render("Сервер. Карты, галерея и администрирование", rows, links, "class-maps")


def client():
    app = Box("app", "App", [], attrs=["user", "doc", "tool", "mapId"], stereo="объект")
    editor = Box("editor", "Editor", ["setTool()", "draw()", "save()", "undo()", "redo()"], stereo="объект")
    io = Box(
        "io",
        "IO",
        ["newDocument()", "normalize()", "drawMap()", "undo()", "redo()", "furnishDungeon()"],
    )
    ui = Box(
        "ui",
        "UI",
        ["bind()", "loadLibrary()", "showGalleryList()", "loadAccount()", "loadAdmin()", "openAuth()"],
    )
    api = Box("api", "API", ["login()", "updateMap()", "gallery()", "vote()", "addComment()"])
    bsp = Box("bsp", "bsp", ["generateDungeonMap()"])
    generator = Box(
        "gen",
        "Generator",
        ["gen_room()", "room_overlapping()", "join_rooms()", "gen_level()"],
        attrs=["width", "height", "max_rooms", "level", "room_list"],
        stereo="",
    )
    rows = [
        [None, app, None],
        [ui, editor, io],
        [api, bsp, generator],
    ]
    links = [
        (editor, app, "depend", "top", "bottom", None),
        (editor, ui, "depend", "left", "right", None),
        (editor, io, "depend", "right", "left", None),
        (ui, api, "depend", "bottom", "top", None),
        (bsp, generator, "depend", "right", "left", "«создаёт»"),
    ]
    render("Клиент", rows, links, "class-client", gap_x=96)


if __name__ == "__main__":
    account()
    maps()
    client()
