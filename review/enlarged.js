'use strict';
const $ = id => document.getElementById(id);
const fmt = n => n.toLocaleString('en-US');
const limit = (n, low, high) => Math.max(low, Math.min(n, high));
const stage = $('stage'), sheet = $('sheet'), ink = $('ink'), comment = $('comment');
const jump = $('jump'), query = $('query');
const pages = new Map(), byId = new Map(), notes = new Map(), first = new Map();
let data, rows, faces, position = -1, storageKey, localOK = true, loaded = false;
let currentBox, zoom = 1, cx, cy, drag, toastTimer, searchTimer, matches = [], marked = 0;
const legacySchema = 'intreccio-enlarged-1';
let active, moving = false, lastPin, totalNotes = 0;
let mode = '', unbacked = false, saving = false, editing = 0;

// Keep the searchable names in memory. Inflate only the blocks being viewed.
async function decode(no) {
  const encoded = $('block' + no).textContent;
  const bytes = Uint8Array.from(atob(encoded), c => c.charCodeAt(0));
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  return new Response(stream).json();
}

async function detail(i) {
  const n = Math.floor(i / data.block);
  if (!pages.has(n)) {
    pages.set(n, decode(n + 1));
    if (pages.size > 6) pages.delete(pages.keys().next().value);
  }
  return (await pages.get(n))[i % data.block];
}

function label(f) {
  return f.cut + ' · ' + (f.family === 'Math' ? 'Math' : f.style);
}
function identity(i) {
  const [face, name] = rows[i];
  return faces[face].id + '/' + name;
}
function metadata(i) {
  const [, , gid, unicode] = rows[i];
  return (unicode || 'Unencoded') + '  ·  GID ' + gid;
}
function toast(message) {
  clearTimeout(toastTimer);
  $('toast').textContent = message;
  $('toast').hidden = false;
  toastTimer = setTimeout(() => { $('toast').hidden = true; }, 3500);
}

function status() {
  $('count').textContent = fmt(totalNotes) + (totalNotes === 1 ? ' comment' : ' comments');
  $('status').textContent = !localOK ? 'Export to save' : moving ? 'Click to place' :
    active?.text.trim() ? 'Saved locally' : active?.x != null ? 'Type to save' : 'Local autosave';
  $('status').classList.toggle('warn', !localOK);
}
function store(key, value) {
  try {
    if (value === null) localStorage.removeItem(storageKey + key);
    else localStorage.setItem(storageKey + key, value);
  } catch {
    if (localOK) toast('Browser storage unavailable. Export your CSV before closing.');
    localOK = false;
  }
}
function validNote(n) {
  return n && typeof n.id === 'string' && /^[A-Za-z0-9_-]{1,80}$/.test(n.id) &&
    typeof n.text === 'string' && ((n.x === null && n.y === null) ||
      [n.x,n.y].every(v => Number.isFinite(v) && Math.abs(v) <= 1e7));
}
function draft(x = null, y = null) {
  const id = Array.from(crypto.getRandomValues(new Uint8Array(16)),
                        v => v.toString(16).padStart(2,'0')).join('');
  return {id, x, y, text:''};
}
function restore() {
  storageKey = data.schema + '/' + data.build + '/';
  const legacy = legacySchema + '/' + data.build + '/';
  try {
    const keys = Object.keys(localStorage);
    for (const base of [legacy, storageKey]) {
      const prefix = base + 'note/';
      for (const key of keys) {
        if (!key.startsWith(prefix)) continue;
        const i = byId.get(key.slice(prefix.length));
        if (i === undefined) continue;
        const stored = localStorage.getItem(key);
        try {
          const list = base === legacy ? [{id:'legacy', x:null, y:null, text:stored}] : JSON.parse(stored);
          if (!Array.isArray(list) || !list.every(validNote) ||
              new Set(list.map(n => n.id)).size !== list.length) throw Error('Invalid local comments');
          replaceList(i, list.filter(n => n.text.trim()));
        } catch { localOK = false; }
      }
    }
    return byId.get(localStorage.getItem(storageKey + 'position') ||
                    localStorage.getItem(legacy + 'position')) ?? 0;
  } catch {
    localOK = false;
    return 0;
  }
}
function replaceList(i, list) {
  totalNotes += list.length - (notes.get(i)?.length || 0);
  if (list.length) notes.set(i, list);
  else notes.delete(i);
}
function saveList(i, list) {
  replaceList(i, list);
  // An empty list also shadows a deleted comment from the original reader.
  store('note/' + identity(i), JSON.stringify(list));
  unbacked = true;
  editing++;
}
function saveActive() {
  const list = [...(notes.get(position) || [])];
  const k = list.findIndex(n => n.id === active.id);
  if (active.text.trim()) {
    if (k < 0) list.push(active);
    else list[k] = active;
  } else if (k >= 0) list.splice(k, 1);
  else return;
  saveList(position, list);
}
function grow() {
  comment.style.height = 'auto';
  comment.style.height = (comment.scrollHeight + 2) + 'px';
}
function coordinateText(n) {
  return n.x === null ? 'Whole glyph' : 'x ' + n.x.toFixed(2) + '   y ' + n.y.toFixed(2);
}
function armMove(on) {
  moving = on;
  stage.classList.toggle('moving', on);
  $('cancelMove').hidden = !on;
  $('place').setAttribute('aria-pressed', String(on));
  status();
}
function displayNotes() {
  const list = notes.get(position) || [];
  return list.some(n => n.id === active.id) ? list : [...list, active];
}
function refreshEditor() {
  const hasNotes = notes.has(position) || active.x !== null;
  $('thread').hidden = !hasNotes;
  document.querySelector('footer').classList.toggle('with-notes', hasNotes);
  const list = displayNotes();
  const picker = $('which');
  picker.replaceChildren();
  list.forEach((n,k) => picker.add(new Option((n.x === null ? 'Note ' : 'Pin ') +
                                              (k+1) + ' / ' + list.length, n.id)));
  picker.value = active.id;
  $('coords').textContent = coordinateText(active);
  $('coords').title = active.x === null ? 'Applies to the whole glyph' : 'Font units from the baseline origin, x right and y up';
  $('place').title = active.x === null ? 'Attach this comment to a point' : 'Move this pin';
  $('place').setAttribute('aria-label', $('place').title);
  $('place').disabled = !currentBox;
  const k = picker.selectedIndex + 1;
  comment.placeholder = active.x !== null ? 'Comment on pin ' + k + '…' :
    hasNotes || !currentBox ? 'Add a general comment…' : 'Click the glyph to pin a comment, or type here…';
  comment.setAttribute('aria-label', 'Comment on ' + identity(position) + ', ' + coordinateText(active));
  grow();
  status();
  drawPins();
}
function selectNote(n, focus = false) {
  armMove(false);
  active = n || notes.get(position)?.[0] || draft();
  comment.value = active.text;
  refreshEditor();
  if (focus) {
    comment.focus({preventScroll:true});
    comment.setSelectionRange(comment.value.length, comment.value.length);
  }
}
function openNote(n) {
  if (document.body.classList.contains('full')) full(false);
  selectNote(n, true);
  revealPin(n);
}
function leaveEditor() {
  if (!active.text.trim()) selectNote();
  stage.focus();
}
$('which').onchange = () => openNote(displayNotes().find(n => n.id === $('which').value));
$('add').onclick = () => openNote(draft());
$('place').onclick = () => {
  armMove(!moving);
  stage.focus();
};
$('cancelMove').onclick = () => { armMove(false); stage.focus(); };
$('remove').onclick = () => {
  if (active.text.trim()) {
    if (!confirm('Delete this comment on ' + identity(position) + '?')) return;
    saveList(position, notes.get(position).filter(n => n.id !== active.id));
  }
  selectNote();
  stage.focus();
};
comment.addEventListener('input', () => {
  if (position < 0) return;
  const wasSaved = Boolean(active.text.trim());
  active = {...active, text:comment.value};
  saveActive();
  if (wasSaved !== Boolean(active.text.trim())) refreshEditor();
  else {
    grow();
    status();
    const badge = $('pins').querySelector('.active button');
    if (badge) badge.title = pinTitle(active);
  }
});
window.addEventListener('beforeunload', event => {
  if (!localOK && unbacked) { event.preventDefault(); event.returnValue = ''; }
});

// Scale is pixels per em and belongs to the family. Only the horizontal
// centre follows individual ink bounds. Coordinates in the SVG are y down.
const views = new Map();
let face, view, frameKey, baseEm, baseHeight, canPan = false, ready = false;
const guideNames = {ascender:'Ascender', capHeight:'Cap height', xHeight:'x-height',
                    baseline:'Baseline', descender:'Descender', axis:'Math axis'};
function referenceY() {
  const scale = referenceEm() * zoom / face.upm;
  // Keep the baseline anchored when the comment editor gains another line.
  const lost = baseHeight - sheet.getBoundingClientRect().height;
  return -(data.frame.top + data.frame.bottom) * face.upm / 2 - lost / (2*scale);
}
const middleX = () => currentBox ? currentBox[0] + currentBox[2]/2 : 0;

function chooseFamily(f) {
  face = f;
  if (!views.has(f.family)) {
    let saved;
    try { saved = Number(localStorage.getItem(storageKey + 'zoom/' + f.family)); } catch {}
    views.set(f.family, {zoom:saved >= 1/128 && saved <= 32 ? saved : 1});
  }
  view = views.get(f.family);
  zoom = view.zoom;
  $('guides').replaceChildren();
  for (const [key,label] of Object.entries(guideNames)) {
    const value = f.metrics[key];
    if (value === undefined) continue;
    const line = document.createElement('div');
    line.className = 'guide ' + key;
    line.dataset.units = value;
    const text = document.createElement('span');
    text.textContent = label + '   ' + String(value).replace('-', '−');
    line.append(text);
    $('guides').append(line);
  }
}

function drawGuides() {
  if ($('guides').hidden) return;
  const r = stage.getBoundingClientRect(), m = sheet.getScreenCTM();
  const rules = [...$('guides').children].map(line =>
    [line, m.f - r.top - Number(line.dataset.units) * m.d]);
  // Keep the rules at their exact heights even when labels would overlap.
  const labels = [];
  for (const [line,y] of rules.sort((a,b) => b[0].classList.contains('baseline') - a[0].classList.contains('baseline'))) {
    line.style.top = y + 'px';
    const below = y < 19;
    const labelY = below ? y + 11 : y - 11;
    line.classList.toggle('below', below);
    const show = y >= 0 && y <= r.height && labels.every(v => Math.abs(v-labelY) > 15);
    line.firstChild.hidden = !show;
    if (show) labels.push(labelY);
  }
}

function toggleGuides() {
  $('guides').hidden = !$('guides').hidden;
  $('toggleGuides').setAttribute('aria-pressed', String(!$('guides').hidden));
  if (ready) drawGuides();
}

// Measure once per window size with the single-line editor. A longer note
// can change the visible area, but must never change the scale of the type.
function referenceEm() {
  const key = [innerWidth,innerHeight,document.body.classList.contains('full')].join('/');
  if (key !== frameKey) {
    const thread = $('thread'), hidden = thread.hidden, height = comment.style.height;
    const footer = thread.parentNode;
    thread.hidden = true;
    footer.classList.remove('with-notes');
    comment.style.height = '42px';
    const r = sheet.getBoundingClientRect();
    baseHeight = r.height;
    baseEm = Math.max(1, Math.min(r.width,r.height)) / (data.frame.top - data.frame.bottom);
    thread.hidden = hidden;
    footer.classList.toggle('with-notes', !hidden);
    comment.style.height = height;
    frameKey = key;
  }
  return baseEm;
}

function viewport() {
  const scale = referenceEm() * zoom / face.upm;
  const r = sheet.getBoundingClientRect();
  return [Math.max(1,r.width)/scale, Math.max(1,r.height)/scale];
}

function paint() {
  if (!ready) return;
  const [w,h] = viewport();
  const [,,width,height] = currentBox || [0,0,0,0];
  const left = cx-w/2, top = cy-h/2;
  sheet.setAttribute('viewBox', [left,top,w,h].join(' '));
  canPan = !!currentBox && (zoom !== 1 || width > w || height > h ||
           Math.abs(cx-middleX()) > .01 || Math.abs(cy-referenceY()) > .01);
  stage.classList.toggle('zoom', canPan);
  $('viewTools').hidden = false;
  $('reset').textContent = Number((zoom*100).toFixed(zoom < .1 ? 1 : 0)) + '%';
  $('fit').disabled = !currentBox;
  $('less').disabled = zoom <= 1/128;
  $('more').disabled = zoom >= 32;
  drawGuides();
  drawPins();
}

// Prefer the same vertical focus while browsing. If a mark lies entirely
// outside that focus, bring it into view by translation alone.
function centreEntry() {
  cx = middleX();
  cy = view.y === undefined ? referenceY() : view.y * face.upm;
  if (!currentBox) return;
  const [,y,,height] = currentBox, [,h] = viewport();
  cy = focusOnInk(cy, y, height, h);
}

function focusOnInk(centre,start,length,visible) {
  const half = Math.abs(visible-length)/2;
  const mid = start + length/2;
  return limit(centre, mid-half, mid+half);
}

function changeScale(n) {
  zoom = view.zoom = limit(n, 1/128, 32);
  store('zoom/' + face.family, String(zoom));
}
function resetView() {
  if (!ready) return;
  changeScale(1);
  delete view.y;
  centreEntry();
  paint();
}
function fitGlyph() {
  if (!currentBox) return;
  const [,y,width,height] = currentBox;
  const [w,h] = viewport();
  changeScale(zoom * Math.min(w/width,h/height));
  cx = middleX();
  cy = y + height/2;
  delete view.y;
  paint();
}
function magnify(factor, evt) {
  if (!ready) return;
  const old = zoom;
  const next = limit(old*factor, 1/128, 32);
  if (Math.abs(next-1) < .000001) return resetView();
  if (evt) {
    const p = new DOMPoint(evt.clientX,evt.clientY).matrixTransform(sheet.getScreenCTM().inverse());
    cx += (p.x-cx) * (1-old/next);
    cy += (p.y-cy) * (1-old/next);
  }
  changeScale(next);
  if (currentBox && !evt) {
    // Keep keyboard zoom usable even for dots, accents and deep descenders.
    const [x,y,width,height] = currentBox, [w,h] = viewport();
    cx = focusOnInk(cx,x,width,w);
    cy = focusOnInk(cy,y,height,h);
  }
  view.y = cy/face.upm;
  paint();
}

function revealPin(n) {
  if (!currentBox || n?.x == null) return;
  const [w,h] = viewport();
  if (Math.abs(cx-n.x) > w/2 || Math.abs(cy+n.y) > h/2) {
    cx = n.x;
    cy = -n.y;
    paint();
  }
}

async function show(i, noteId) {
  if (!Number.isInteger(i) || i < 0 || i >= rows.length) return;
  position = i;
  const [fi, name] = rows[i];
  $('face').value = String(fi);
  $('number').value = fmt(i + 1);
  $('prev').disabled = !i;
  $('next').disabled = i === rows.length - 1;
  $('name').textContent = name;
  $('name').title = identity(i);
  $('info').textContent = metadata(i);
  $('identity').title = metadata(i) + ' · ' + identity(i);
  document.title = name + ' · ' + label(faces[fi]) + ' · Intreccio';
  ready = false;
  chooseFamily(faces[fi]);
  currentBox = null;
  stage.classList.remove('drawable');
  lastPin = null;
  selectNote(notes.get(i)?.find(n => n.id === noteId));
  store('position', identity(i));
  drag = null;
  stage.classList.remove('zoom', 'drag');
  $('empty').hidden = true;
  ink.removeAttribute('d');
  try {
    const [path, advance] = await detail(i);
    if (position !== i) return;
    if (!path) {
      ready = true;
      centreEntry();
      paint();
      $('empty').textContent = 'No ink · ' + advance + ' units of advance';
      $('empty').hidden = false;
      return;
    }
    ink.setAttribute('d', path);
    const b = ink.getBBox();
    if (b.width <= 0 || b.height <= 0) throw Error('Empty bounds');
    currentBox = [b.x, -b.y - b.height, b.width, b.height];
    stage.classList.add('drawable');
    $('place').disabled = false;
    if ($('thread').hidden) comment.placeholder = 'Click the glyph to pin a comment, or type here…';
    ready = true;
    centreEntry();
    paint();
    if (noteId) revealPin(active);
  } catch (e) {
    if (i === position) {
      $('empty').textContent = 'Drawing unavailable. Reopen the original HTML file.';
      $('empty').hidden = false;
    }
    console.error(e);
  }
}
function step(n) {
  if (loaded && position + n >= 0 && position + n < rows.length) show(position + n);
}
$('prev').onclick = () => step(-1);
$('next').onclick = () => step(1);
$('face').onchange = () => {
  const f = Number($('face').value);
  show(byId.get(faces[f].id + '/' + rows[position][1]) ?? first.get(f));
  stage.focus();
};
$('number').onfocus = () => $('number').select();
$('number').onclick = () => $('number').select();
function goToNumber() {
  const value = $('number').value.replace(/[,\s]/g, '');
  const n = Number(value);
  if (!/^\d+$/.test(value) || n < 1 || n > rows.length) {
    toast('Enter a position from 1 to ' + fmt(rows.length) + '.');
  } else if (position !== n - 1) show(n - 1);
  $('number').value = fmt(position + 1);
}
$('number').onchange = goToNumber;
$('number').onkeydown = e => {
  if (e.key === 'Escape') $('number').value = fmt(position + 1);
  if (e.key === 'Enter' || e.key === 'Escape') { e.preventDefault(); stage.focus(); }
};

function full(on) {
  document.body.classList.toggle('full', on);
  if (on) {
    stage.focus();
    if (document.fullscreenEnabled && !document.fullscreenElement)
      document.documentElement.requestFullscreen().catch(() => {});
  } else {
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
    grow();
  }
}
document.addEventListener('fullscreenchange', () => {
  if (!document.fullscreenElement) full(false);
});
$('focus').onclick = () => full(true);
$('exit').onclick = () => full(false);
$('fit').onclick = fitGlyph;
$('reset').onclick = resetView;
$('more').onclick = () => magnify(1.5);
$('less').onclick = () => magnify(1/1.5);
$('toggleGuides').onclick = toggleGuides;
stage.addEventListener('wheel', e => {
  if (!ready || e.ctrlKey || e.metaKey || e.target.closest('#viewTools')) return;
  e.preventDefault();
  magnify(Math.exp(-limit(e.deltaY * (e.deltaMode ? 16 : 1), -160, 160) * .003), e);
}, {passive:false});
// The path's screen transform already includes the y reflection, the centred
// SVG viewport and the current zoom/pan. Invert it before changing the layout.
function screenPoint(n) {
  return new DOMPoint(n.x,n.y).matrixTransform(ink.getScreenCTM());
}
function pinTitle(n) {
  return coordinateText(n) + (n.text ? ' · ' + n.text : ' · Add a comment');
}
function drawPins() {
  const layer = $('pins');
  layer.replaceChildren();
  if (!currentBox || !active) return;
  const r = stage.getBoundingClientRect(), used = [];
  // Offset the numbered handles, keeping each actual location visible. Prefer
  // a free handle position so even closely spaced findings can be selected.
  displayNotes().forEach((n,k) => {
    if (n.x === null) return;
    const p = screenPoint(n), x = p.x - r.left, y = p.y - r.top;
    if (x < 0 || y < 0 || x > r.width || y > r.height) return;
    const marker = document.createElement('div');
    marker.className = 'pin' + (n.id === active.id ? ' active' : '');
    marker.style.left = x + 'px';
    marker.style.top = y + 'px';
    const spot = document.createElement('span'), stem = document.createElement('span');
    spot.className = 'spot';
    stem.className = 'stem';
    const b = document.createElement('button');
    b.textContent = String(k+1);
    b.title = pinTitle(n);
    b.setAttribute('aria-label', 'Pin ' + (k+1) + ', ' + coordinateText(n));
    b.setAttribute('aria-pressed', String(n.id === active.id));
    b.onclick = () => openNote(n.id === active.id ? active : n);
    let dx = 19, dy = -19;
    search: for (const radius of [27,53,79]) {
      for (const a of [-1,-3,1,3,0,4,-2,2]) {
        const u = radius * Math.cos(a * Math.PI / 4), v = radius * Math.sin(a * Math.PI / 4);
        if (x+u < 15 || y+v < 15 || x+u > r.width-15 || y+v > r.height-15) continue;
        dx = u;
        dy = v;
        if (used.every(([sx,sy]) => Math.hypot(x+dx-sx,y+dy-sy) > 26)) break search;
      }
    }
    used.push([x+dx,y+dy]);
    b.style.left = dx + 'px';
    b.style.top = dy + 'px';
    stem.style.width = Math.hypot(dx,dy) - 11 + 'px';
    stem.style.transform = 'translateY(-50%) rotate(' + Math.atan2(dy,dx) + 'rad) translateX(5px)';
    marker.append(stem, spot, b);
    layer.appendChild(marker);
  });
}
function placePin(e) {
  if (!currentBox) return;
  // A second tap on the same still-empty point retains double-click zoom.
  if (!moving && lastPin && lastPin.id === active.id && !active.text.trim() &&
      e.timeStamp - lastPin.time < 350 && Math.hypot(e.clientX-lastPin.x,e.clientY-lastPin.y) < 5) {
    const previous = lastPin.previous;
    lastPin = null;
    selectNote(previous);
    stage.focus();
    zoom !== 1 ? resetView() : magnify(2,e);
    return;
  }
  const p = new DOMPoint(e.clientX,e.clientY).matrixTransform(ink.getScreenCTM().inverse());
  const x = Number(p.x.toFixed(2)), y = Number(p.y.toFixed(2));
  if (moving) {
    active = {...active, x, y};
    saveActive();
    lastPin = null;
    openNote(active);
  } else {
    const n = draft(x, y);
    lastPin = {id:n.id, time:e.timeStamp, x:e.clientX, y:e.clientY, previous:active};
    openNote(n);
  }
}
stage.onpointerdown = e => {
  if (!e.isPrimary || e.button !== 0 || e.target.closest('button, #viewTools')) return;
  // Suppress the synthetic mouse press after a tap. It would take focus back
  // from the editor after pointerup has placed the pin.
  if (e.pointerType !== 'mouse') e.preventDefault();
  stage.setPointerCapture(e.pointerId);
  drag = {id:e.pointerId, x:e.clientX, y:e.clientY, cx, cy, scale:sheet.getScreenCTM().a};
};
stage.onpointermove = e => {
  if (!drag || drag.id !== e.pointerId) return;
  const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
  if (Math.hypot(dx,dy) > 4) drag.moved = true;
  if (!drag.moved || !canPan) return;
  stage.classList.add('drag');
  const [x,y,w,h] = currentBox;
  cx = limit(drag.cx - dx/drag.scale, Math.min(drag.cx,x), Math.max(drag.cx,x+w));
  cy = limit(drag.cy - dy/drag.scale, Math.min(drag.cy,y), Math.max(drag.cy,y+h));
  view.y = cy/face.upm;
  paint();
};
stage.onpointerup = e => {
  if (!drag || drag.id !== e.pointerId) return;
  const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
  const tap = !drag.moved && Math.hypot(dx,dy) <= 4;
  drag = null;
  stage.classList.remove('drag');
  if (tap) placePin(e);
  else if (!canPan && Math.abs(dx) > 54 && Math.abs(dx) > 2 * Math.abs(dy))
    step(dx < 0 ? 1 : -1);
};
stage.onpointercancel = () => { drag = null; stage.classList.remove('drag'); };
new ResizeObserver(() => {
  if (!ready) return;
  if (zoom === 1 && view.y === undefined) centreEntry();
  paint();
}).observe(sheet);
window.addEventListener('resize', grow);

// Search is a jump, never a filter on the sequence or the exported comments.
function findRows(q, commentsOnly) {
  const terms = q.trim().split(/\s+/).filter(Boolean);
  const single = terms.find(t => [...t].length === 1);
  const literal = single ? 'U+' + single.codePointAt(0).toString(16).toUpperCase().padStart(4, '0') : '';
  const hits = [];
  const faceWords = faces.map(f => (label(f) + ' ' + f.family + ' ' + f.id).toLowerCase());
  const current = rows[position][0];
  const indices = commentsOnly ? [...notes.keys()].sort((a,b) => a-b) : rows.keys();
  for (const i of indices) for (const note of commentsOnly ? notes.get(i) : [null]) {
    const [fi, name, gid, codes] = rows[i];
    let rank = 0, ok = true;
    for (const term of terms) {
      const low = term.toLowerCase();
      if (term.startsWith('=') && term.length > 1) ok = term.slice(1) === name;
      else if (/^gid:\d+$/i.test(term)) ok = gid === Number(term.slice(4));
      else if (/^u\+[0-9a-f]+$/i.test(term)) ok = codes.split(' ').includes(term.toUpperCase());
      else if (term === single) ok = codes.split(' ').includes(literal) || name === term ||
        (commentsOnly && note.text.toLowerCase().includes(low));
      else if (term === name) rank += 0;
      else if (name.toLowerCase() === low) rank += 1;
      else if (name.toLowerCase().startsWith(low)) rank += 2;
      else if (name.toLowerCase().includes(low) || faceWords[fi].includes(low) ||
               (commentsOnly && note.text.toLowerCase().includes(low))) rank += 3;
      else ok = false;
      if (!ok) break;
    }
    if (ok) hits.push([i, 2 * rank + (terms.length && fi !== current ? 1 : 0), note]);
  }
  if (terms.length) hits.sort((a,b) => a[1] - b[1] || a[0] - b[0]);
  return hits;
}
function choose([i, , note]) {
  jump.close();
  if (note && document.body.classList.contains('full')) full(false);
  show(i, note?.id);
  stage.focus();
}
function listHits() {
  clearTimeout(searchTimer);
  searchTimer = null;
  const commentsOnly = mode === 'notes';
  matches = findRows(query.value, commentsOnly);
  marked = 0;
  const list = $('results');
  list.replaceChildren();
  $('matches').textContent = !matches.length ? (commentsOnly && !notes.size ?
    'No comments yet. Write a note in the box below a glyph.' : 'No matches') :
    fmt(matches.length) + (matches.length === 1 ? ' match' : ' matches');
  appendHits();
  if (list.firstChild) list.firstChild.classList.add('selected');
  list.scrollTop = 0;
}
function appendHits() {
  const list = $('results'), start = list.childElementCount;
  for (const hit of matches.slice(start, start + 100)) {
    const [i, , note] = hit;
    const [fi, name] = rows[i];
    const b = document.createElement('button');
    b.className = 'result';
    const title = document.createElement('b'), face = document.createElement('span');
    const desc = document.createElement('small');
    title.textContent = name;
    face.textContent = label(faces[fi]);
    const count = notes.get(i)?.length || 0;
    desc.textContent = (i + 1) + '  ·  ' + metadata(i) + (note ?
      '  ·  ' + coordinateText(note) + '  ·  ' + note.text :
      count ? '  ·  ' + count + (count === 1 ? ' comment' : ' comments') : '');
    b.append(title, face, desc);
    b.onclick = () => choose(hit);
    list.appendChild(b);
  }
}
$('results').onscroll = e => {
  const list = e.target;
  if (list.scrollTop + list.clientHeight >= list.scrollHeight - 150) appendHits();
};
function openDialog(kind) {
  mode = kind;
  $('dialogTitle').textContent = {find:'Find a glyph',notes:'Comments',help:'Using the reader'}[kind];
  $('tips').hidden = kind !== 'help';
  for (const el of [query, $('matches'), $('results')]) el.hidden = kind === 'help';
  query.value = '';
  query.placeholder = kind === 'notes' ? 'Find a comment or glyph' : 'Name, character, U+ code, face or GID';
  jump.showModal();
  if (kind !== 'help') { listHits(); query.focus(); }
}
query.oninput = () => { clearTimeout(searchTimer); searchTimer = setTimeout(listHits, 65); };
query.onkeydown = e => {
  if (e.isComposing) return;
  if (!['Enter','ArrowUp','ArrowDown'].includes(e.key)) return;
  e.preventDefault();
  if (searchTimer) { listHits(); searchTimer = null; }
  const list = $('results').children;
  if (!list.length) return;
  if (e.key === 'Enter') return choose(matches[marked]);
  if (e.key === 'ArrowDown' && marked === list.length - 1) appendHits();
  list[marked].classList.remove('selected');
  marked = limit(marked + (e.key === 'ArrowDown' ? 1 : -1), 0, list.length - 1);
  list[marked].classList.add('selected');
  list[marked].scrollIntoView({block:'nearest'});
};
jump.querySelector('.close').onclick = () => jump.close();
jump.onclick = e => {
  const r = jump.getBoundingClientRect();
  if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
    jump.close();
};
jump.onclose = () => { clearTimeout(searchTimer); searchTimer = null; };
$('find').onclick = () => openDialog('find');
$('notes').onclick = () => openDialog('notes');
$('help').onclick = () => openDialog('help');

const resetDialog = $('resetDialog');
$('restart').onclick = () => {
  if (!loaded || saving || $('import').disabled) return;
  $('eraseNotes').checked = false;
  $('eraseLabel').textContent = 'Also delete all local comments and pins for this build (' + fmt(totalNotes) + ')';
  $('applyReset').textContent = 'Reset view';
  resetDialog.showModal();
};
$('cancelReset').onclick = () => resetDialog.close();
$('eraseNotes').onchange = () => {
  $('applyReset').textContent = $('eraseNotes').checked ? 'Reset and delete notes' : 'Reset view';
};
$('applyReset').onclick = async () => {
  const erase = $('eraseNotes').checked;
  let failed = false;
  try {
    // The original reader can supply fallback notes on reload.
    const prefixes = [legacySchema + '/' + data.build + '/', storageKey];
    for (const key of Object.keys(localStorage)) {
      if (prefixes.some(p => key.startsWith(p + 'zoom/') || key === p + 'position' ||
          (erase && key.startsWith(p + 'note/')))) localStorage.removeItem(key);
    }
  } catch { failed = true; }
  if (erase) {
    notes.clear();
    totalNotes = 0;
    unbacked = false;
    editing++;
  }
  views.clear();
  if ($('guides').hidden) toggleGuides();
  resetDialog.close();
  await show(0);
  stage.focus();
  toast(failed ? 'Reset in this tab only. Browser storage is unavailable.' :
    erase ? 'Review reset. Local notes deleted.' : 'View reset. Notes kept.');
};

// One row per comment, in reader order. Preserve Unicode and multiline text.
// The source references and digests tie a note to one exact authored instance.
const oldColumns = ['schema','instance_id','comment','glyph_name','postscript_name','family',
  'cut','style','gid','unicode_sequence','review_position','advance_width','upm',
  'source_route','source_key','source_ids','manifest','outline_sha256',
  'after_face_sha256','after_build_sha256','proof_revision'];
const columns = [...oldColumns,'comment_id','comment_number','pin_x','pin_y','pin_space'];
function pinSpace(i) {
  return 'Glyph origin on baseline, x right, y up, ' + faces[rows[i][0]].upm + ' font units/em';
}
async function csvFields(i, note, number, legacy = false) {
  const [fi, name, gid, codes] = rows[i], f = faces[fi];
  const [, advance, route, refs, digest] = await detail(i);
  const pointer = identity(i).replaceAll('~','~0').replaceAll('/','~1');
  const row = [legacy ? legacySchema : data.schema, identity(i), note.text, name, f.id, f.family, f.cut, f.style,
    gid, codes, i + 1, advance, f.upm, route[0], route[1], JSON.stringify(refs),
    'catalogue/manifest.json#/' + pointer, digest, f.after, data.build, data.revision].map(String);
  if (!legacy) row.push(note.id, String(number), note.x?.toFixed(2) ?? '',
    note.y?.toFixed(2) ?? '', note.x === null ? '' : pinSpace(i));
  return row;
}
function line(fields) {
  return fields.map(value => '"' + value.replaceAll('"','""') + '"').join(',') + '\r\n';
}
async function exportCSV() {
  if (saving || !loaded) return;
  if (!notes.size) return toast('Add a comment to export a CSV.');
  const snapshot = [...notes].sort((a,b) => a[0] - b[0])
    .flatMap(([i,list]) => list.map((n,k) => [i,n,k+1]));
  const version = editing;
  saving = true;
  $('export').disabled = true;
  try {
    const output = ['\ufeff', line(columns)];
    for (const [i, note, number] of snapshot) output.push(line(await csvFields(i, note, number)));
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob(output, {type:'text/csv;charset=utf-8'}));
    link.download = 'Intreccio-enlarged-' + data.build.slice(0,10) + '.csv';
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 60000);
    if (editing === version) unbacked = false;
    toast('Exported ' + fmt(snapshot.length) + (snapshot.length === 1 ? ' comment.' : ' comments.'));
  } catch (e) {
    toast('Export failed. Keep this page open and retry.');
    console.error(e);
  } finally {
    saving = false;
    $('export').disabled = false;
  }
}
function parseCSV(text) {
  const records = [];
  let fields = [], value = '', quoted = false, closed = false;
  text = text.replace(/^\ufeff/,'');
  for (let k = 0; k < text.length; k++) {
    const c = text[k];
    if (quoted) {
      if (c !== '"') value += c;
      else if (text[k + 1] === '"') { value += '"'; k++; }
      else { quoted = false; closed = true; }
    } else if (c === ',' || c === '\n' || c === '\r') {
      fields.push(value);
      value = '';
      closed = false;
      if (c !== ',') {
        if (fields.length > 1 || fields[0]) records.push(fields);
        fields = [];
        if (c === '\r' && text[k + 1] === '\n') k++;
      }
    } else if (closed) throw Error('Unexpected character after closing quote.');
    else if (c === '"') {
      if (value) throw Error('Unexpected quote in CSV.');
      quoted = true;
    } else value += c;
  }
  if (quoted) throw Error('Truncated CSV field.');
  if (fields.length || value || closed) records.push([...fields, value]);
  return records;
}
async function importCSV(file) {
  if (!file) return;
  $('import').disabled = true;
  try {
    const [head, ...records] = parseCSV(await file.text());
    const sameHeader = keys => head && head.length === keys.length &&
      keys.every((field,k) => head[k] === field);
    const legacy = sameHeader(oldColumns);
    if (!legacy && !sameHeader(columns)) throw Error('Select a CSV from the enlarged reader.');
    const incoming = new Map();
    for (const fields of records) {
      const i = byId.get(fields[1]);
      if (i === undefined || fields.length !== head.length) throw Error('Incomplete or unknown row.');
      const [id, number, sx, sy] = legacy ? ['legacy','1','',''] : fields.slice(oldColumns.length);
      const n = {id, text:fields[2], x:sx === '' ? null : Number(sx), y:sy === '' ? null : Number(sy)};
      if (!validNote(n) || !/^[1-9]\d*$/.test(number))
        throw Error('Invalid comment ID, number or pin coordinates.');
      const expected = await csvFields(i, n, number, legacy);
      if (fields.some((v,k) => v !== expected[k]))
        throw Error('This CSV does not match the current build, glyphs or pin format.');
      if (!incoming.has(i)) incoming.set(i, new Map());
      const group = incoming.get(i);
      if (group.has(id)) throw Error('Duplicate comment ID on ' + fields[1] + '.');
      n.text = n.text.replace(/\r\n?/g, '\n');
      group.set(id, n);
    }
    // Validate every row before touching local notes. Match by persistent ID,
    // never by the display number, which changes when a pin is deleted.
    const edits = new Map();
    let conflicts = 0, count = 0;
    for (const [i, group] of incoming) {
      const list = [...(notes.get(i) || [])];
      for (const n of group.values()) {
        if (!n.text.trim()) continue;
        const k = list.findIndex(a => a.id === n.id);
        if (k === -1) list.push(n);
        else {
          const a = list[k];
          if (n.text === a.text && n.x === a.x && n.y === a.y) continue;
          conflicts++;
          list[k] = n;
        }
        count++;
        edits.set(i,list);
      }
    }
    if (conflicts && !confirm('Replace ' + conflicts + ' conflicting local comment(s)? Cancel to keep all current notes.')) return;
    for (const [i,list] of edits) saveList(i,list);
    if (edits.has(position)) selectNote(notes.get(position).find(n => n.id === active.id));
    else status();
    toast(count ? 'Imported ' + fmt(count) + (count === 1 ? ' comment.' : ' comments.') : 'No new comments.');
  } catch (e) {
    toast('Import cancelled. ' + e.message);
  } finally { $('import').disabled = false; }
}
$('export').onclick = exportCSV;
$('import').onclick = () => $('file').click();
$('file').onchange = () => {
  const file = $('file').files[0];
  $('file').value = '';
  importCSV(file);
};

document.addEventListener('keydown', e => {
  if (!loaded || jump.open || resetDialog.open || e.isComposing || e.defaultPrevented) return;
  const k = e.key, cmd = e.ctrlKey || e.metaKey;
  if (cmd && k.toLowerCase() === 's') { e.preventDefault(); exportCSV(); return; }
  if (moving && k === 'Escape') { e.preventDefault(); armMove(false); return; }
  if (e.target === comment) {
    if (k === 'Escape') { e.preventDefault(); leaveEditor(); }
    if (cmd && k === 'Enter') { e.preventDefault(); step(e.shiftKey ? -1 : 1); comment.focus(); }
    return;
  }
  if (e.target.matches('input, select')) return;
  if (k === '/' || (cmd && k.toLowerCase() === 'f')) {
    e.preventDefault();
    openDialog('find');
    return;
  }
  if (cmd || e.altKey) return;
  switch (k) {
    case 'ArrowRight': case ']': step(1); break;
    case 'ArrowLeft': case '[': step(-1); break;
    case 'Home': show(0); break;
    case 'End': show(rows.length - 1); break;
    case 'f': case 'F': full(!document.body.classList.contains('full')); break;
    case 'Escape':
      if (document.body.classList.contains('full')) full(false);
      else resetView();
      break;
    case 'c': case 'C':
      if (document.body.classList.contains('full')) full(false);
      comment.focus();
      break;
    case '+': case '=': magnify(1.5); break;
    case '-': case '_': magnify(1 / 1.5); break;
    case '0': resetView(); break;
    case 'z': case 'Z': fitGlyph(); break;
    case 'g': case 'G': toggleGuides(); break;
    case '?': openDialog('help'); break;
    default: return;
  }
  e.preventDefault();
});

async function start() {
  if (!window.DecompressionStream) {
    $('empty').textContent = 'Open this file in a recent version of Chrome, Firefox, Edge or Safari.';
    return;
  }
  data = await decode(0);
  rows = data.entries;
  faces = data.faces;
  for (let i = 0; i < rows.length; i++) {
    byId.set(identity(i), i);
    if (!first.has(rows[i][0])) first.set(rows[i][0], i);
  }
  if (byId.size !== rows.length) throw Error('Duplicate glyph identity');
  faces.forEach((f,i) => $('face').add(new Option(label(f), i)));
  $('total').textContent = fmt(rows.length);
  for (const id of ['face','find','focus','number','import','export','comment','notes','restart'])
    $(id).disabled = false;
  const initial = restore();
  await show(initial);
  loaded = true;
  if (!localOK) toast('Local saving is unavailable. Export before closing.');
}
start().catch(e => {
  $('empty').textContent = 'The drawing index could not load. Reopen the complete HTML file in a browser.';
  $('empty').hidden = false;
  console.error(e);
});
