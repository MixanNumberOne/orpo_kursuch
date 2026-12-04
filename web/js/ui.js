const UI = (() => {
  let authMode = "login";
  let authSuccess = null;

  function toast(message, kind) {
    const el = document.createElement("div");
    el.className = `toast${kind ? ` toast--${kind}` : ""}`;
    el.textContent = message;
    document.getElementById("toasts").append(el);
    setTimeout(() => el.remove(), 3600);
  }

  function run(fn) {
    return Promise.resolve().then(fn).catch((err) => toast(err.message || "Ошибка", "error"));
  }

  function fmt(iso) {
    const date = new Date(iso);
    return Number.isNaN(date.getTime()) ? (iso || "") : date.toLocaleString("ru-RU");
  }

  function openAuth(message, onSuccess) {
    authSuccess = onSuccess || null;
    const modal = document.getElementById("modal-auth");
    document.getElementById("auth-message").textContent = message || "Войдите, чтобы открыть остальные возможности.";
    document.getElementById("auth-error").textContent = "";
    modal.hidden = false;
    document.getElementById("auth-username").focus();
  }

  function closeAuth() {
    document.getElementById("modal-auth").hidden = true;
    document.getElementById("auth-password").value = "";
    authSuccess = null;
  }

  function setAuthMode(mode) {
    authMode = mode;
    const register = mode === "register";
    document.getElementById("auth-title").textContent = register ? "Регистрация" : "Вход";
    document.getElementById("auth-submit").textContent = register ? "Создать аккаунт" : "Войти";
    document.getElementById("auth-mode").textContent = register ? "Уже есть аккаунт" : "Создать аккаунт";
    document.getElementById("auth-password").autocomplete = register ? "new-password" : "current-password";
  }

  async function submitAuth(event) {
    event.preventDefault();
    const username = document.getElementById("auth-username").value.trim();
    const password = document.getElementById("auth-password").value;
    const error = document.getElementById("auth-error");
    error.textContent = "";
    try {
      const data = authMode === "register"
        ? await API.register(username, password)
        : await API.login(username, password);
      App.user = data.user;
      renderAuth();
      await ensureTaxonomy();
      const done = authSuccess;
      closeAuth();
      toast(authMode === "register" ? "Аккаунт создан" : "Вы вошли");
      if (done) await done();
    } catch (err) {
      error.textContent = err.message;
    }
  }

  function renderAuth() {
    const box = document.getElementById("auth-box");
    box.innerHTML = "";
    if (!App.user) {
      document.body.classList.remove("page--auth");
      const button = document.createElement("button");
      button.type = "button";
      button.className = "button";
      button.textContent = "Войти";
      button.addEventListener("click", () => openAuth());
      box.append(button);
    } else {
      document.body.classList.add("page--auth");
      const name = document.createElement("span");
      name.className = "header__user";
      name.textContent = App.user.username;
      const button = document.createElement("button");
      button.type = "button";
      button.className = "button";
      button.textContent = "Выйти";
      button.addEventListener("click", () => run(() => Editor.logout()));
      box.append(name, button);
    }
    Editor.syncHistory();
    const adminNav = document.getElementById("btn-nav-admin");
    if (adminNav) adminNav.hidden = !(App.user && App.user.is_admin);
  }

  function renderLayers() {
    const list = document.getElementById("layer-list");
    if (!list || !App.doc) return;
    list.innerHTML = "";
    const ordered = App.doc.layers.map((layer, index) => ({ layer, index })).reverse();
    ordered.forEach(({ layer, index }) => {
      const row = document.createElement("div");
      row.className = `layer${layer.id === App.doc.activeLayerId ? " layer--active" : ""}`;
      row.addEventListener("click", () => {
        if (!App.user) { openAuth("Это доступно после входа"); return; }
        App.doc.activeLayerId = layer.id;
        renderLayers();
        Editor.syncStatus();
      });
      const eye = iconButton(layer.visible ? "Скрыть" : "Показать", () => Editor.toggleLayer(layer.id, "visible"));
      eye.textContent = layer.visible ? "👁" : "🚫";
      const lock = iconButton(layer.locked ? "Разблокировать" : "Заблокировать", () => Editor.toggleLayer(layer.id, "locked"));
      lock.textContent = layer.locked ? "🔒" : "🔓";
      const name = document.createElement("input");
      name.className = "layer__name";
      name.value = layer.name;
      name.maxLength = 40;
      name.addEventListener("click", (event) => event.stopPropagation());
      name.addEventListener("focus", () => { if (App.user) IO.arm(App.doc); });
      name.addEventListener("input", () => {
        if (!App.user) return;
        layer.name = name.value.trim() || "Карта";
        Editor.markDirty();
      });
      name.addEventListener("blur", () => { if (IO.commit(App.doc)) Editor.syncHistory(); });
      const kind = document.createElement("span");
      kind.className = "layer__kind";
      kind.textContent = layer.kind === "tiles" ? "тайлы" : "объекты";
      row.append(
        eye, lock, name, kind,
        iconButton("Поверх", () => Editor.moveLayer(index, 1), "↑"),
        iconButton("Под", () => Editor.moveLayer(index, -1), "↓"),
        iconButton("Удалить", () => Editor.deleteLayer(layer.id), "✕"),
      );
      list.append(row);
    });
  }

  function iconButton(title, onClick, text) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "button button--tiny";
    button.title = title;
    button.textContent = text || title;
    button.addEventListener("click", (event) => {
      event.stopPropagation();
      if (!App.user) { openAuth("Это доступно после входа"); return; }
      onClick();
    });
    return button;
  }

  function syncGrid() {
    const grid = App.doc.grid;
    App.syncing = true;
    document.getElementById("grid-show").checked = grid.show !== false;
    document.getElementById("grid-cell").value = grid.cell;
    document.getElementById("grid-cell-val").textContent = grid.cell;
    document.getElementById("grid-ox").value = grid.offsetX;
    document.getElementById("grid-ox-val").textContent = grid.offsetX;
    document.getElementById("grid-oy").value = grid.offsetY;
    document.getElementById("grid-oy-val").textContent = grid.offsetY;
    document.getElementById("grid-color").value = /^#[0-9a-fA-F]{6}$/.test(grid.color) ? grid.color : "#d9c07a";
    App.syncing = false;
  }

  function renderTaxonomy() {
    const select = document.getElementById("map-folder");
    const current = App.folderId ? String(App.folderId) : "";
    select.innerHTML = `<option value="">Без папки</option>${App.folders.map((folder) => `<option value="${folder.id}">${escapeText(folder.name)}</option>`).join("")}`;
    select.value = App.folders.some((folder) => String(folder.id) === current) ? current : "";
    renderMapTags();
  }

  function renderMapTags() {
    const list = document.getElementById("map-tags-list");
    const toggle = document.getElementById("map-tags-toggle");
    const query = (document.getElementById("map-tags-search").value || "").trim().toLowerCase();
    const selected = App.tags.filter((tag) => App.tagIds.includes(tag.id)).map((tag) => tag.name);
    toggle.textContent = selected.length ? selected.join(", ") : "Теги";
    list.innerHTML = "";
    if (!App.tags.length) {
      const note = document.createElement("p");
      note.className = "text text--muted";
      note.textContent = App.user ? "Тегов пока нет. Их создаёт администратор." : "Теги появятся после входа.";
      list.append(note);
      return;
    }
    const ordered = App.tags.slice().sort((a, b) => {
      const rank = (name) => {
        const text = name.toLowerCase();
        if (!query) return 0;
        if (text.startsWith(query)) return 0;
        if (text.includes(query)) return 1;
        return 2;
      };
      const diff = rank(a.name) - rank(b.name);
      return diff || a.name.localeCompare(b.name, "ru");
    });
    let shown = 0;
    for (const tag of ordered) {
      const label = document.createElement("label");
      const match = !query || tag.name.toLowerCase().includes(query);
      label.className = match ? "field field--check" : "field field--check field--miss";
      label.dataset.auth = "Теги доступны после входа";
      if (match) shown += 1;
      const input = document.createElement("input");
      input.type = "checkbox";
      input.value = tag.id;
      input.checked = App.tagIds.includes(tag.id);
      label.append(input, document.createTextNode(tag.name));
      list.append(label);
    }
    if (!shown) {
      const note = document.createElement("p");
      note.className = "text text--muted";
      note.textContent = "Ничего не найдено";
      list.prepend(note);
    }
  }

  function escapeText(value) {
    return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[ch]));
  }

  async function ensureTaxonomy() {
    if (!App.user) { App.folders = []; App.tags = []; renderTaxonomy(); return; }
    const [folders, tags] = await Promise.all([API.folders(), API.tags()]);
    App.folders = folders.items;
    App.tags = tags.items;
    renderTaxonomy();
  }

  function showInspector() {
    const found = IO.findItem(App.doc, App.selection);
    const box = document.getElementById("inspector");
    if (!found) { box.hidden = true; return; }
    box.hidden = false;
    App.syncing = true;
    document.getElementById("prop-text").value = found.item.text || "";
    document.getElementById("prop-desc").value = found.item.description || "";
    App.syncing = false;
  }

  function hideTooltip() {
    document.getElementById("tooltip").hidden = true;
  }

  function showTooltip(event, text) {
    const tip = document.getElementById("tooltip");
    tip.hidden = false;
    tip.textContent = text;
    tip.style.left = `${event.clientX + 14}px`;
    tip.style.top = `${event.clientY + 14}px`;
  }

  async function loadLibrary() {
    await ensureTaxonomy();
    const data = await API.maps(App.libraryFolder, App.libraryTag);
    renderLibraryFilters();
    const box = document.getElementById("library-maps");
    box.innerHTML = "";
    if (!data.items.length) {
      const note = document.createElement("p");
      note.className = "text text--muted";
      note.textContent = "Карт пока нет. Сохраните карту из редактора.";
      box.append(note);
      return;
    }
    for (const item of data.items) box.append(mapCard(item));
  }

  function renderLibraryFilters() {
    document.getElementById("folder-all").classList.toggle("button--active", App.libraryFolder === "all");
    document.getElementById("folder-root").classList.toggle("button--active", App.libraryFolder === "root");
    const currentTag = App.tags.find((tag) => tag.id === App.libraryTag);
    document.getElementById("library-tag-toggle").textContent = currentTag ? currentTag.name : "Все теги";
    const folders = document.getElementById("library-folders");
    folders.innerHTML = "";
    for (const folder of App.folders) {
      const row = document.createElement("div");
      row.className = "row";
      const open = document.createElement("button");
      open.type = "button";
      open.className = `button button--nav${String(App.libraryFolder) === String(folder.id) ? " button--active" : ""}`;
      open.textContent = folder.name;
      open.addEventListener("click", () => { App.libraryFolder = String(folder.id); run(loadLibrary); });
      const rename = document.createElement("button");
      rename.type = "button";
      rename.className = "button button--tiny";
      rename.textContent = "Имя";
      rename.addEventListener("click", () => run(async () => {
        const name = prompt("Новое название папки", folder.name);
        if (name === null) return;
        await API.renameFolder(folder.id, name.trim());
        toast("Папка переименована");
        await loadLibrary();
      }));
      const del = document.createElement("button");
      del.type = "button";
      del.className = "button button--tiny button--danger";
      del.textContent = "✕";
      del.addEventListener("click", () => run(async () => {
        if (!confirm(`Удалить папку «${folder.name}»? Карты останутся в библиотеке.`)) return;
        await API.deleteFolder(folder.id);
        if (String(App.libraryFolder) === String(folder.id)) App.libraryFolder = "all";
        if (App.folderId === folder.id) App.folderId = null;
        toast("Папка удалена, карты перенесены в корень");
        await loadLibrary();
      }));
      row.append(open, rename, del);
      folders.append(row);
    }
    const tags = document.getElementById("library-tags");
    const query = (document.getElementById("library-tag-search").value || "").trim().toLowerCase();
    tags.innerHTML = "";
    const all = document.createElement("button");
    all.type = "button";
    all.className = `button button--nav${!App.libraryTag ? " button--active" : ""}`;
    all.textContent = "Все теги";
    all.hidden = !!query && !"все теги".includes(query);
    all.addEventListener("click", () => {
      App.libraryTag = null;
      document.getElementById("library-tag-panel").hidden = true;
      run(loadLibrary);
    });
    tags.append(all);
    const visibleTags = App.tags.filter((tag) => !query || tag.name.toLowerCase().includes(query));
    if (!visibleTags.length && query) {
      const note = document.createElement("p");
      note.className = "text text--muted";
      note.textContent = "Ничего не найдено";
      tags.append(note);
    }
    for (const tag of visibleTags) {
      const row = document.createElement("div");
      row.className = "row";
      const filter = document.createElement("button");
      filter.type = "button";
      filter.className = `button button--nav${App.libraryTag === tag.id ? " button--active" : ""}`;
      filter.textContent = tag.name;
      filter.addEventListener("click", () => {
        App.libraryTag = tag.id;
        document.getElementById("library-tag-panel").hidden = true;
        run(loadLibrary);
      });
      if (App.user && App.user.is_admin) {
        const del = document.createElement("button");
        del.type = "button";
        del.className = "button button--tiny button--danger";
        del.textContent = "✕";
        del.addEventListener("click", () => run(async () => {
          if (!confirm(`Удалить тег «${tag.name}»?`)) return;
          await API.deleteTag(tag.id);
          if (App.libraryTag === tag.id) App.libraryTag = null;
          App.tagIds = App.tagIds.filter((id) => id !== tag.id);
          await loadLibrary();
        }));
        row.append(filter, del);
      } else {
        row.append(filter);
      }
      tags.append(row);
    }
  }

  function mapCard(item) {
    const card = document.createElement("article");
    card.className = "card";
    if (item.preview) {
      const img = document.createElement("img");
      img.className = "card__image";
      img.alt = item.name;
      img.src = item.preview;
      card.append(img);
    } else {
      const empty = document.createElement("div");
      empty.className = "card__empty";
      empty.textContent = "Без превью";
      card.append(empty);
    }
    const pad = document.createElement("div");
    pad.className = "card__body";
    const title = document.createElement("h3");
    title.className = "card__title";
    title.textContent = item.name;
    const meta = document.createElement("p");
    meta.className = "text text--muted";
    const tagNames = (item.tags || []).map((tag) => tag.name).join(", ");
    meta.textContent = `${fmt(item.updated_at)}${item.is_public ? " · публичная" : ""}${tagNames ? ` · ${tagNames}` : ""}`;
    const actions = document.createElement("div");
    actions.className = "row";
    actions.append(
      actionButton("Открыть", () => Editor.openMap(item.id)),
      actionButton("Дублировать", async () => {
        const copy = await API.duplicate(item.id);
        toast(`Создана «${copy.name}»`);
        await loadLibrary();
      }),
      actionButton("Удалить", async () => {
        if (!confirm(`Удалить карту «${item.name}»?`)) return;
        await API.deleteMap(item.id);
        if (App.mapId === item.id) Editor.resetDocument();
        toast("Карта удалена");
        await loadLibrary();
      }, true),
    );
    pad.append(title, meta, actions);
    card.append(pad);
    return card;
  }

  function actionButton(text, fn, danger) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `button button--tiny${danger ? " button--danger" : ""}`;
    button.textContent = text;
    button.addEventListener("click", () => run(fn));
    return button;
  }

  async function showGalleryList() {
    document.getElementById("gallery-list").hidden = false;
    document.getElementById("gallery-detail").hidden = true;
    const data = await API.gallery(document.getElementById("gallery-sort").value);
    const box = document.getElementById("gallery-list");
    box.innerHTML = "";
    if (!data.items.length) {
      const note = document.createElement("p");
      note.className = "text text--muted";
      note.textContent = "Публичных карт пока нет.";
      box.append(note);
      return;
    }
    for (const item of data.items) {
      const card = document.createElement("article");
      card.className = "card";
      if (item.preview) {
        const img = document.createElement("img");
      img.className = "card__image";
        img.alt = item.name;
        img.src = item.preview;
        card.append(img);
      } else {
        const empty = document.createElement("div");
        empty.className = "card__empty";
        empty.textContent = "Без превью";
        card.append(empty);
      }
      const pad = document.createElement("div");
      pad.className = "card__body";
      const title = document.createElement("h3");
    title.className = "card__title";
      title.textContent = item.name;
      const meta = document.createElement("p");
      meta.className = "text text--muted";
      meta.textContent = `${item.author} · ${fmt(item.updated_at)} · комментариев: ${item.comment_count}`;
      const score = document.createElement("span");
      score.className = "vote__value";
      showScore(score, item.score);
      const open = actionButton("Открыть", () => window.go(`gallery/${item.id}`));
      pad.append(title, meta, score, open);
      card.append(pad);
      box.append(card);
    }
  }

  async function openGalleryMap(id) {
    const data = await API.galleryMap(id);
    App.galleryMapId = data.id;
    document.getElementById("gallery-list").hidden = true;
    document.getElementById("gallery-detail").hidden = false;
    document.getElementById("gallery-title").textContent = data.name;
    document.getElementById("gallery-author").textContent = `${data.author} · ${fmt(data.updated_at)}`;
    showScore(document.getElementById("gallery-score"), data.score);
    markVote(data.my_vote);
    const doc = IO.normalize(data.data);
    const canvas = document.getElementById("gallery-canvas");
    const scale = Math.min(1, 860 / (doc.cols * 16));
    const draw = () => IO.drawMap(canvas, doc, { scale, player: true, editor: false });
    IO.drawMap(canvas, doc, { scale, player: true, editor: false, redraw: draw });
    const box = document.getElementById("gallery-comments");
    box.innerHTML = "";
    if (!data.comments.length) {
      const note = document.createElement("p");
      note.className = "text text--muted";
      note.textContent = "Комментариев пока нет";
      box.append(note);
    }
    for (const comment of data.comments) {
      const article = document.createElement("article");
      article.className = "comment";
      const head = document.createElement("strong");
      head.className = "comment__author";
      head.textContent = `${comment.author} · ${fmt(comment.created_at)}`;
      const text = document.createElement("p");
      text.className = "comment__text";
      text.textContent = comment.text;
      article.append(head, text);
      if (comment.mine) article.append(actionButton("Удалить", async () => {
        await API.deleteComment(comment.id);
        toast("Комментарий удалён");
        await openGalleryMap(id);
      }, true));
      box.append(article);
    }
  }

  function bindRange(id, key, labelId) {
    const el = document.getElementById(id);
    const commit = () => { if (IO.commit(App.doc)) { Editor.markDirty(); Editor.syncHistory(); } };
    el.addEventListener("pointerdown", () => { if (App.user) IO.arm(App.doc); });
    el.addEventListener("focus", () => { if (App.user) IO.arm(App.doc); });
    el.addEventListener("input", () => {
      if (App.syncing || !App.user) return;
      App.doc.grid[key] = Number(el.value);
      document.getElementById(labelId).textContent = el.value;
      Editor.markDirty();
      Editor.draw();
    });
    el.addEventListener("pointerup", commit);
    el.addEventListener("change", commit);
    el.addEventListener("blur", commit);
  }

  function blockPremium(event) {
    if (App.user) return;
    const el = event.target.closest("[data-auth]");
    if (!el) return;
    event.preventDefault();
    event.stopPropagation();
    if (document.getElementById("modal-auth").hidden) openAuth(el.getAttribute("data-auth"));
  }

  function showScore(el, score) {
    const value = Number(score) || 0;
    el.textContent = String(value);
    el.classList.toggle("vote__value--pos", value >= 0);
    el.classList.toggle("vote__value--neg", value < 0);
  }

  function markVote(value) {
    const up = document.getElementById("vote-up");
    const down = document.getElementById("vote-down");
    up.classList.toggle("button--active", value === 1);
    down.classList.toggle("button--active", value === -1);
    up.setAttribute("aria-pressed", value === 1 ? "true" : "false");
    down.setAttribute("aria-pressed", value === -1 ? "true" : "false");
    up.title = value === 1 ? "Убрать лайк" : "Лайк";
    down.title = value === -1 ? "Убрать дизлайк" : "Дизлайк";
    up.setAttribute("aria-label", up.title);
    down.setAttribute("aria-label", down.title);
  }

  async function castVote(value) {
    if (!App.user) { openAuth("Оценки доступны после входа"); return; }
    const button = document.getElementById(value === 1 ? "vote-up" : "vote-down");
    const next = button.getAttribute("aria-pressed") === "true" ? 0 : value;
    const data = await API.vote(App.galleryMapId, next);
    showScore(document.getElementById("gallery-score"), data.score);
    markVote(data.my_vote);
  }

  function paintAccount(user) {
    const name = document.getElementById("account-name");
    const role = document.getElementById("account-role");
    const since = document.getElementById("account-since");
    if (name) name.textContent = user.username || "Профиль";
    if (role) {
      role.textContent = user.is_admin ? "Администратор" : "Пользователь";
      role.classList.toggle("account__role--admin", !!user.is_admin);
    }
    if (since) since.textContent = user.created_at ? `С ${fmt(user.created_at)}` : "";
  }

  async function loadAccount() {
    const data = await API.account();
    App.user = data.user;
    renderAuth();
    document.getElementById("account-login").value = data.user.username;
    document.getElementById("account-email").value = data.user.email || "";
    paintAccount(data.user);
    const maps = await API.maps("all");
    const count = document.getElementById("account-count");
    if (count) count.textContent = String(maps.items.length);
    const box = document.getElementById("account-maps");
    box.innerHTML = "";
    if (!maps.items.length) {
      const note = document.createElement("p");
      note.className = "text text--muted";
      note.textContent = "Карт пока нет. Сохраните карту из редактора.";
      box.append(note);
      return;
    }
    for (const item of maps.items) box.append(mapCard(item));
  }

  let adminCache = null;
  let adminCommentMapId = null;

  function searchQuery(id) {
    return (document.getElementById(id).value || "").trim().toLowerCase();
  }

  function menuLabel(toggleId, title, shown, total) {
    const toggle = document.getElementById(toggleId);
    toggle.textContent = shown === total ? `${title} · ${total}` : `${title} · ${shown} из ${total}`;
  }

  function emptyNote(box, text) {
    const note = document.createElement("p");
    note.className = "text text--muted";
    note.textContent = text;
    box.append(note);
  }

  function adminLine(text, button) {
    const row = document.createElement("div");
    row.className = "admin__row";
    const label = document.createElement("span");
    label.textContent = text;
    row.append(label);
    if (button) row.append(button);
    return row;
  }

  function matchedItems(items, query, textOf) {
    const found = [];
    for (const item of items) {
      const text = textOf(item).toLowerCase();
      if (!query) found.push({ item, rank: 0 });
      else if (text.startsWith(query)) found.push({ item, rank: 0 });
      else if (text.includes(query)) found.push({ item, rank: 1 });
    }
    found.sort((a, b) => a.rank - b.rank || textOf(a.item).localeCompare(textOf(b.item), "ru"));
    return found.map((entry) => entry.item);
  }

  function renderAdminTags() {
    const box = document.getElementById("admin-tags");
    if (!box || !adminCache) return;
    const query = searchQuery("admin-tags-search");
    const tags = matchedItems(adminCache.tags, query, (tag) => tag.name);
    box.innerHTML = "";
    menuLabel("admin-tags-toggle", "Теги", tags.length, adminCache.tags.length);
    if (!tags.length) {
      emptyNote(box, query ? "Ничего не найдено" : "Тегов пока нет");
      return;
    }
    for (const tag of tags) {
      const button = actionButton("Удалить", async () => {
        if (!confirm(`Удалить тег «${tag.name}»?`)) return;
        await API.deleteAdminTag(tag.id);
        if (App.libraryTag === tag.id) App.libraryTag = null;
        App.tagIds = App.tagIds.filter((id) => id !== tag.id);
        toast("Тег удалён");
        await ensureTaxonomy();
        await loadAdmin();
      }, true);
      box.append(adminLine(tag.name, button));
    }
  }

  function renderAdminUsers() {
    const box = document.getElementById("admin-users");
    if (!box || !adminCache) return;
    const query = searchQuery("admin-users-search");
    const users = matchedItems(adminCache.users, query, (user) => `${user.username} ${user.email || ""}`);
    box.innerHTML = "";
    menuLabel("admin-users-toggle", "Пользователи", users.length, adminCache.users.length);
    if (!users.length) {
      emptyNote(box, query ? "Ничего не найдено" : "Пользователей нет");
      return;
    }
    for (const user of users) {
      const title = `${user.username}${user.email ? ` · ${user.email}` : ""}${user.is_admin ? " · администратор" : ""}`;
      let button = null;
      if (!App.user || user.id !== App.user.id) {
        button = actionButton("Удалить", async () => {
          if (!confirm(`Удалить пользователя «${user.username}» и его карты?`)) return;
          await API.deleteUser(user.id);
          toast("Пользователь удалён");
          await loadAdmin();
        }, true);
      }
      box.append(adminLine(title, button));
    }
  }

  function compareMaps(a, b, sort) {
    if (sort === "name") return a.name.localeCompare(b.name, "ru");
    if (sort === "owner") return a.owner.localeCompare(b.owner, "ru") || a.name.localeCompare(b.name, "ru");
    if (sort === "old") return String(a.updated_at).localeCompare(String(b.updated_at));
    if (sort === "public") return Number(b.is_public) - Number(a.is_public) || a.name.localeCompare(b.name, "ru");
    if (sort === "hidden") return Number(a.is_public) - Number(b.is_public) || a.name.localeCompare(b.name, "ru");
    return String(b.updated_at).localeCompare(String(a.updated_at));
  }

  function renderAdminMaps() {
    const box = document.getElementById("admin-maps");
    if (!box || !adminCache) return;
    const query = searchQuery("admin-maps-search");
    const sort = document.getElementById("admin-maps-sort").value;
    const maps = adminCache.maps.filter((map) => {
      if (!query) return true;
      return map.name.toLowerCase().includes(query) || map.owner.toLowerCase().includes(query);
    }).sort((a, b) => compareMaps(a, b, sort));
    box.innerHTML = "";
    menuLabel("admin-maps-toggle", "Карты", maps.length, adminCache.maps.length);
    if (!maps.length) {
      emptyNote(box, query ? "Ничего не найдено" : "Карт нет");
      return;
    }
    for (const map of maps) {
      const title = `${map.name} · ${map.owner}${map.is_public ? " · публичная" : " · скрыта"}`;
      const row = adminLine(title);
      const actions = document.createElement("div");
      actions.className = "row";
      actions.append(actionButton("Комментарии", () => showMapComments(map)));
      if (map.is_public) {
        actions.append(actionButton("Скрыть", async () => {
          await API.hideMap(map.id);
          toast("Карта скрыта");
          await loadAdmin();
        }));
      }
      row.append(actions);
      box.append(row);
    }
  }

  function showMapComments(map) {
    adminCommentMapId = map.id;
    document.getElementById("admin-comments-search").value = "";
    document.querySelectorAll(".combo__panel").forEach((item) => { item.hidden = true; });
    document.getElementById("admin-comments-panel").hidden = false;
    renderAdminComments();
    document.getElementById("admin-comments-search").focus();
    document.getElementById("admin-comments-toggle").scrollIntoView({ block: "nearest" });
  }

  function compareComments(a, b, sort) {
    if (sort === "old") return String(a.created_at).localeCompare(String(b.created_at));
    if (sort === "map") return a.map_name.localeCompare(b.map_name, "ru") || String(b.created_at).localeCompare(String(a.created_at));
    if (sort === "author") return a.author.localeCompare(b.author, "ru") || String(b.created_at).localeCompare(String(a.created_at));
    return String(b.created_at).localeCompare(String(a.created_at));
  }

  function renderAdminComments() {
    const box = document.getElementById("admin-comments");
    const filter = document.getElementById("admin-comments-map");
    if (!box || !filter || !adminCache) return;
    filter.innerHTML = "";
    if (adminCommentMapId == null) filter.hidden = true;
    else {
      const map = adminCache.maps.find((item) => item.id === adminCommentMapId);
      const named = adminCache.comments.find((item) => item.map_id === adminCommentMapId);
      const label = document.createElement("span");
      label.textContent = `Карта «${map ? map.name : (named ? named.map_name : "без названия")}»`;
      const clear = document.createElement("button");
      clear.type = "button";
      clear.className = "button button--tiny";
      clear.textContent = "Все";
      clear.addEventListener("click", () => {
        adminCommentMapId = null;
        renderAdminComments();
      });
      filter.hidden = false;
      filter.append(label, clear);
    }
    const query = searchQuery("admin-comments-search");
    const sort = document.getElementById("admin-comments-sort").value;
    const source = adminCommentMapId == null
      ? adminCache.comments
      : adminCache.comments.filter((comment) => comment.map_id === adminCommentMapId);
    const comments = matchedItems(source, query, (comment) => `${comment.author} ${comment.map_name} ${comment.text}`)
      .sort((a, b) => compareComments(a, b, sort));
    box.innerHTML = "";
    menuLabel("admin-comments-toggle", "Комментарии", comments.length, source.length);
    if (!comments.length) {
      emptyNote(box, query ? "Ничего не найдено" : (adminCommentMapId == null ? "Комментариев нет" : "У этой карты нет комментариев"));
      return;
    }
    for (const comment of comments) {
      const button = actionButton("Удалить", async () => {
        await API.deleteAdminComment(comment.id);
        toast("Комментарий удалён");
        await loadAdmin();
      }, true);
      box.append(adminLine(`${comment.author} · ${comment.map_name}: ${comment.text}`, button));
    }
  }

  async function loadAdmin() {
    const data = await API.adminOverview();
    const tags = await API.tags();
    adminCache = {
      users: data.users,
      maps: data.maps,
      comments: data.comments,
      tags: tags.items || [],
    };
    renderAdminTags();
    renderAdminUsers();
    renderAdminMaps();
    renderAdminComments();
  }

  function bindCombo(toggleId, panelId) {
    const toggle = document.getElementById(toggleId);
    const panel = document.getElementById(panelId);
    toggle.addEventListener("click", (event) => {
      event.stopPropagation();
      const willOpen = panel.hidden;
      document.querySelectorAll(".combo__panel").forEach((item) => { item.hidden = true; });
      panel.hidden = !willOpen;
      if (willOpen) {
        const field = panel.querySelector("input");
        if (field) field.focus();
      }
    });
  }

  function bind() {
    document.addEventListener("click", blockPremium, true);
    document.addEventListener("pointerdown", blockPremium, true);
    document.getElementById("auth-form").addEventListener("submit", submitAuth);
    document.getElementById("auth-close").addEventListener("click", closeAuth);
    document.getElementById("auth-mode").addEventListener("click", () => setAuthMode(authMode === "login" ? "register" : "login"));
    document.getElementById("modal-auth").addEventListener("click", (event) => {
      if (event.target.id === "modal-auth") closeAuth();
    });
    document.getElementById("btn-nav-editor").addEventListener("click", () => window.go("editor"));
    document.getElementById("btn-nav-library").addEventListener("click", () => window.go("library"));
    document.getElementById("btn-nav-gallery").addEventListener("click", () => window.go("gallery"));
    document.getElementById("btn-nav-account").addEventListener("click", () => window.go("account"));
    document.getElementById("btn-nav-admin").addEventListener("click", () => window.go("admin"));
    bindCombo("map-tags-toggle", "map-tags-panel");
    bindCombo("library-tag-toggle", "library-tag-panel");
    bindCombo("admin-tags-toggle", "admin-tags-panel");
    bindCombo("admin-users-toggle", "admin-users-panel");
    bindCombo("admin-maps-toggle", "admin-maps-panel");
    bindCombo("admin-comments-toggle", "admin-comments-panel");
    document.addEventListener("click", (event) => {
      if (event.target.closest(".combo")) return;
      document.querySelectorAll(".combo__panel").forEach((panel) => { panel.hidden = true; });
    });
    document.getElementById("map-tags-search").addEventListener("input", renderMapTags);
    document.getElementById("library-tag-search").addEventListener("input", renderLibraryFilters);
    document.getElementById("admin-tags-search").addEventListener("input", renderAdminTags);
    document.getElementById("admin-users-search").addEventListener("input", renderAdminUsers);
    document.getElementById("admin-maps-search").addEventListener("input", renderAdminMaps);
    document.getElementById("admin-maps-sort").addEventListener("change", renderAdminMaps);
    document.getElementById("admin-comments-search").addEventListener("input", renderAdminComments);
    document.getElementById("admin-comments-sort").addEventListener("change", renderAdminComments);
    document.querySelectorAll("[data-tab]").forEach((button) => {
      button.addEventListener("click", () => {
        document.querySelectorAll("[data-tab]").forEach((item) => item.classList.toggle("button--active", item === button));
        document.querySelectorAll("[data-panel]").forEach((panel) => { panel.hidden = panel.dataset.panel !== button.dataset.tab; });
      });
    });
    document.getElementById("map-name").addEventListener("input", () => Editor.markDirty());
    document.getElementById("map-folder").addEventListener("change", () => {
      if (App.syncing) return;
      const value = document.getElementById("map-folder").value;
      App.folderId = value ? Number(value) : null;
      Editor.markDirty();
    });
    document.getElementById("map-tags").addEventListener("change", (event) => {
      if (App.syncing || event.target.type !== "checkbox") return;
      App.tagIds = [...document.querySelectorAll("#map-tags input:checked")].map((input) => Number(input.value));
      const selected = App.tags.filter((tag) => App.tagIds.includes(tag.id)).map((tag) => tag.name);
      document.getElementById("map-tags-toggle").textContent = selected.length ? selected.join(", ") : "Теги";
      Editor.markDirty();
    });
    document.getElementById("map-public").addEventListener("change", () => { if (!App.syncing) Editor.markDirty(); });
    document.getElementById("grid-show").addEventListener("change", () => {
      if (!App.user || App.syncing) return;
      IO.arm(App.doc);
      App.doc.grid.show = document.getElementById("grid-show").checked;
      IO.commit(App.doc);
      Editor.markDirty();
      Editor.syncHistory();
      Editor.draw();
    });
    bindRange("grid-cell", "cell", "grid-cell-val");
    bindRange("grid-ox", "offsetX", "grid-ox-val");
    bindRange("grid-oy", "offsetY", "grid-oy-val");
    const color = document.getElementById("grid-color");
    color.addEventListener("focus", () => { if (App.user) IO.arm(App.doc); });
    color.addEventListener("input", () => {
      if (!App.user || App.syncing) return;
      App.doc.grid.color = color.value;
      Editor.markDirty();
      Editor.draw();
    });
    color.addEventListener("change", () => { if (IO.commit(App.doc)) Editor.syncHistory(); });
    const propText = document.getElementById("prop-text");
    const propDesc = document.getElementById("prop-desc");
    for (const input of [propText, propDesc]) {
      input.addEventListener("focus", () => { if (App.user) IO.arm(App.doc); });
      input.addEventListener("blur", () => { if (IO.commit(App.doc)) Editor.syncHistory(); });
    }
    propText.addEventListener("input", () => {
      if (App.syncing) return;
      const found = IO.findItem(App.doc, App.selection);
      if (!found) return;
      found.item.text = propText.value;
      Editor.markDirty();
      Editor.draw();
    });
    propDesc.addEventListener("input", () => {
      if (App.syncing) return;
      const found = IO.findItem(App.doc, App.selection);
      if (!found) return;
      found.item.description = propDesc.value;
      Editor.markDirty();
      Editor.draw();
    });
    document.getElementById("prop-delete").addEventListener("click", () => Editor.deleteSelection());
    document.getElementById("folder-all").addEventListener("click", () => { App.libraryFolder = "all"; run(loadLibrary); });
    document.getElementById("folder-root").addEventListener("click", () => { App.libraryFolder = "root"; run(loadLibrary); });
    document.getElementById("folder-form").addEventListener("submit", (event) => {
      event.preventDefault();
      const input = document.getElementById("new-folder");
      run(async () => {
        await API.createFolder(input.value.trim());
        input.value = "";
        toast("Папка создана");
        await loadLibrary();
      });
    });
    document.getElementById("account-login-form").addEventListener("submit", (event) => {
      event.preventDefault();
      run(async () => {
        const data = await API.changeUsername(document.getElementById("account-login").value.trim());
        App.user = data.user;
        renderAuth();
        paintAccount(data.user);
        toast("Логин изменён");
      });
    });
    document.getElementById("account-email-form").addEventListener("submit", (event) => {
      event.preventDefault();
      run(async () => {
        const data = await API.changeEmail(document.getElementById("account-email").value.trim());
        App.user = data.user;
        toast("Почта изменена");
      });
    });
    document.getElementById("account-password-form").addEventListener("submit", (event) => {
      event.preventDefault();
      const current = document.getElementById("account-current");
      const next = document.getElementById("account-new");
      run(async () => {
        await API.changePassword(current.value, next.value);
        current.value = "";
        next.value = "";
        toast("Пароль изменён");
      });
    });
    document.getElementById("admin-tag-form").addEventListener("submit", (event) => {
      event.preventDefault();
      const input = document.getElementById("admin-tag");
      run(async () => {
        await API.createTag(input.value.trim());
        input.value = "";
        toast("Тег создан");
        await ensureTaxonomy();
        await loadAdmin();
      });
    });
    document.getElementById("gallery-sort").addEventListener("change", () => run(showGalleryList));
    document.getElementById("gallery-back").addEventListener("click", () => window.go("gallery"));
    document.getElementById("vote-up").addEventListener("click", () => run(() => castVote(1)));
    document.getElementById("vote-down").addEventListener("click", () => run(() => castVote(-1)));
    document.getElementById("comment-form").addEventListener("submit", (event) => {
      event.preventDefault();
      if (!App.user) { openAuth("Комментарии доступны после входа"); return; }
      run(async () => {
        await API.addComment(App.galleryMapId, document.getElementById("comment-text").value);
        document.getElementById("comment-text").value = "";
        toast("Комментарий добавлен");
        await openGalleryMap(App.galleryMapId);
      });
    });
    document.getElementById("export-close").addEventListener("click", () => { document.getElementById("modal-export").hidden = true; });
    document.getElementById("share-close").addEventListener("click", () => { document.getElementById("modal-share").hidden = true; });
    document.getElementById("gen-cancel").addEventListener("click", () => { document.getElementById("modal-gen").hidden = true; App.previewDoc = null; });
    document.getElementById("modal-export").addEventListener("click", (event) => { if (event.target.id === "modal-export") event.currentTarget.hidden = true; });
    document.getElementById("modal-share").addEventListener("click", (event) => { if (event.target.id === "modal-share") event.currentTarget.hidden = true; });
    document.getElementById("modal-gen").addEventListener("click", (event) => {
      if (event.target.id === "modal-gen") { event.currentTarget.hidden = true; App.previewDoc = null; }
    });
  }

  return {
    toast, run, openAuth, closeAuth, renderAuth, renderLayers, syncGrid, renderTaxonomy,
    ensureTaxonomy, showInspector, hideTooltip, showTooltip,
    loadLibrary, loadAccount, loadAdmin, showGalleryList, openGalleryMap, bind,
  };
})();
