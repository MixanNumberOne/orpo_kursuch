from pathlib import Path
import re

from config import BASE_DIR

IMAGE_EXT = {".png", ".webp", ".gif", ".jpg", ".jpeg"}
FOLDER_RE = re.compile(r"^[A-Za-zА-Яа-яЁё0-9_\-]{1,40}$")
# Эти имена уже заняты инструментами, которые рисуют клетки, а не спрайт.
RESERVED = {"wall", "floor", "empty", "select", "door", "text", "sprite"}

# Ключ — имя файла. Значение — подпись в палитре.
TEXTURE_NAMES = {
    "wall-0.png": "Кирпич",
    "wall-1.png": "Камень",
    "wall-2.png": "Кладка",
    "floor-0.png": "Земля",
    "floor-1.png": "Плитка",
    "floor-2.png": "Дерево",
    "floor-3.png": "Брусчатка",
    "door.png": "Дверь",
    "chest-0.png": "Сундук",
    "chest-1.png": "Сундук",
    "chest-2.png": "Сундук",
    "enemy-0.png": "Рыцарь",
    "enemy-3.png": "Гоблин",
    "enemy-4.png": "Разбойник",
    "enemy-1.png": "Слизень",
    "enemy-2.png": "Паук",
    "trap-0.png": "Ловушка",
    "trap-1.png": "Ловушка",
    "trap-2.png": "Ловушка",
    "water-0.png": "Вода",
    "water-1.png": "Вода",
    "water-2.png": "Вода",
    "lava-0.png": "Лава",
    "lava-1.png": "Лава",
    "lava-2.png": "Лава",
    "decor-0.png": "Ящик",
    "decor-1.png": "Бочка",
    "decor-2.png": "Зелье",
    "decor-3.png": "Щит",
    "decor-4.png": "Наковальня",
    "decor-5.png": "Молот",
    "anvil-0.png": "Наковальня",
    "decor-6.png": "Летучая мышь",
}

# Ключ — тип спрайта. Значение — название инструмента.
SPRITE_TYPES = {
    "wall": "Стена",
    "floor": "Пол",
    "door": "Дверь",
    "empty": "Ластик",
    "select": "Выбор",
    "chest": "Сундук",
    "enemy": "Противник",
    "trap": "Ловушка",
    "water": "Вода",
    "lava": "Лава",
    "decor": "Декор",
}

# Ключ — имя каталога. Значение — подпись каталога.
CATALOG_NAMES = {
    "wall": "Стены",
    "floor": "Полы",
    "door": "Двери",
    "chest": "Сундуки",
    "enemy": "Противники",
    "trap": "Ловушки",
    "water": "Вода",
    "lava": "Лава",
    "decor": "Декор",
}

# Файлы остаются в каталоге для старых карт и не попадают в палитру.
ARCHIVED = {"decor-6.png", "anvil-0.png"}
# Эти номера уже заняты старыми кодами клеток: 103, 104 и 204.
RESERVED_INDEX = {"wall": {3, 4}, "floor": {4}}


def texture_name(filename):
    return TEXTURE_NAMES.get(filename) or Path(filename).stem


def texture_catalog(root=None):
    base = Path(root) if root is not None else BASE_DIR / "static" / "textures"
    doors = _images(base / "door")
    return {
        "walls": _indexed(base / "wall", "wall"),
        "floors": _indexed(base / "floor", "floor"),
        "door": doors[0] if doors else None,
        "folders": list_texture_folders(base),
        "types": SPRITE_TYPES,
        "catalogs": CATALOG_NAMES,
    }


def _file_order(filename):
    names = list(TEXTURE_NAMES)
    if filename in TEXTURE_NAMES:
        return (0, names.index(filename))
    return (1, filename.lower())


def _images(folder):
    if not folder.is_dir() or not FOLDER_RE.fullmatch(folder.name):
        return []
    files = []
    for path in folder.iterdir():
        if not path.is_file() or path.suffix.lower() not in IMAGE_EXT or path.name in ARCHIVED:
            continue
        if path.name.startswith(".") or not FOLDER_RE.fullmatch(path.stem):
            continue
        files.append({
            "file": path.name,
            "name": texture_name(path.name),
            "src": f"/static/textures/{folder.name}/{path.name}",
        })
    files.sort(key=lambda item: _file_order(item["file"]))
    return files


def _suffix(filename):
    match = re.search(r"-(\d+)$", Path(filename).stem)
    return int(match.group(1)) if match else None


def _indexed(folder, kind):
    reserved = RESERVED_INDEX.get(kind, set())
    placed = {}
    rest = []
    for item in _images(folder):
        index = _suffix(item["file"])
        if index is None or index in reserved or index in placed:
            rest.append(item)
            continue
        placed[index] = {**item, "index": index}
    cursor = 0
    for item in rest:
        while cursor in reserved or cursor in placed:
            cursor += 1
        placed[cursor] = {**item, "index": cursor}
        cursor += 1
    return [placed[index] for index in sorted(placed)]


def list_texture_folders(root=None):
    base = Path(root) if root is not None else BASE_DIR / "static" / "textures"
    if not base.is_dir():
        return []
    folders = []
    for folder in sorted(base.iterdir(), key=lambda path: path.name.lower()):
        if not folder.is_dir() or not FOLDER_RE.fullmatch(folder.name) or folder.name in RESERVED:
            continue
        files = _images(folder)
        if not files:
            continue
        folders.append({
            "id": folder.name,
            "title": CATALOG_NAMES.get(folder.name, folder.name),
            "builtin": folder.name in SPRITE_TYPES,
            "files": files,
        })
    return folders
