/* ================================================================
   Boxes.py – Generator configuration page  (generator.js)
   ================================================================ */

/* Touch args page init */

/**
 * Called from the generator page onload.
 * numHide mirrors the same argument as initArgsPage().
 */
function initTouchArgs(numHide) {
    // Before initArgsPage: its change listeners then run after the artist filter.
    _initArtistPicker();

    // Reuse the existing initArgsPage from self.js
    if (typeof initArgsPage === 'function') initArgsPage(numHide);

    // Wrap the global refreshPreview so bulk template loading can suppress it.
    _wrapRefreshPreview();

    // Wire preview_img load/error to remove the loading spinner.
    const img = document.getElementById('preview_img');
    if (img) {
        // With "show fill" on, the visible preview is the inline svg, fetched
        // after the <img> has loaded: the loading state lasts until it is in place.
        img.addEventListener('load',  () => {
            if (previewFillEnabled) _loadInlinePreviewFill(img.src);
            else _hidePreviewLoading();
        });
        img.addEventListener('error', _hidePreviewLoading);
        img.addEventListener('error', _onPreviewError);
        img.addEventListener('load',  _syncSlideMeIcon);
        const slideMe = document.getElementById('slide-me-icon');
        if (slideMe) slideMe.addEventListener('dragstart', _onSlideMeDragStart);
        img.addEventListener('load',  _updateAutoLabel);
    }

    // "Show fill" checkbox next to the zoom controls starts checked (default true).
    const fillToggle = document.getElementById('preview-fill-toggle');
    if (fillToggle) previewFillEnabled = fillToggle.checked;

    // Wire up the sticky action bar buttons
    _bindTouchActionBar();

    // Batch: configurations kept aside, downloaded together.
    _initBatch();

    // Machine config panel (localStorage-backed)
    if (typeof initMachineConfigPanel === 'function') initMachineConfigPanel();

    // Auto-size inputs/selects if field-sizing:content is unsupported (Firefox < 128)
    if (!CSS.supports('field-sizing', 'content')) {
        _autoSizeAllFields();
    }
}

/* ----------------------------------------------------------------
   Preview "show fill" toggle
   ----------------------------------------------------------------
   The cut file itself is line-art only (no <path fill>, by design --
   laser software decides per color-layer whether to fill). This toggle
   is a preview-only aid: on the client we fetch the same preview svg as
   text, inline it into the page (an <img> can't have its inner <path>
   elements restyled), and set fill=stroke on paths whose stroke color
   matches the SOLID_FILL role so the on-screen preview looks filled.
   The downloaded/generated file is never touched. Defaults to on. */

let previewFillEnabled = true;

/* ----------------------------------------------------------------
   "Slide me" drag-out icon (sticky action bar, between Generate and
   Download)
   ----------------------------------------------------------------
   Only a real <img src="..."> is natively draggable out of the browser
   (onto a laser app / the desktop) in every browser -- when "Show fill" is
   on, the visible preview is an inline <svg> injected as markup (see the
   toggle above), which most browsers won't let you drag out as a file.
   This icon is always a plain <img> pointed at the same preview url, kept
   in sync on every preview reload, so dragging works regardless of the
   Show fill toggle. */

/** Name of the file to download, as the server gives it (Boxes.fileName): for the
 *  Miniature Workshop the main character and the date, else the generator. */
function _downloadFileName() {
    const form = document.getElementById('arguments');
    const generator = form ? form.getAttribute('action').split('/').pop() : 'boxes';
    if (!document.getElementById('Character_resource')) return generator;
    // The first line of the caption: the main character, else the pets.
    const [characterName, pets] = _captionParts();
    const subject = characterName || pets;
    const slug = subject.normalize('NFKD').replace(/[^\x00-\x7f]/g, '')
        .replace(/[^A-Za-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
    const now = new Date();
    const date = [now.getFullYear(), now.getMonth() + 1, now.getDate()]
        .map(n => String(n).padStart(2, '0')).join('-');
    return slug ? slug + '-' + date : generator;
}

/* The previewed file, kept in memory for the "Grab me" drag: {src, url} (blob url).
   A drag that names a server address makes the browser render the file again when
   it is dropped, which takes seconds: the Finder then got an empty file. */
let _slideMeFile = {src: '', url: ''};

/** Copy the preview just loaded (the browser has it in cache) into a blob url. */
function _keepSlideMeFile(src) {
    if (!/[?&]render=4/.test(src) || _slideMeFile.src === src) return;
    if (_slideMeFile.url) URL.revokeObjectURL(_slideMeFile.url);
    _slideMeFile = {src: src, url: ''};
    fetch(src)
        .then(resp => resp.ok ? resp.blob() : Promise.reject(new Error('preview failed')))
        .then(blob => {
            if (_slideMeFile.src !== src) return;  // a newer preview came in the meantime
            _slideMeFile.url = URL.createObjectURL(new Blob([blob], {type: 'image/svg+xml'}));
        })
        .catch(() => {});
}

/* Dragging the icon gives the previewed file under its name (Chromium browsers:
   "DownloadURL", which the Finder and the desktop take). Until the copy is ready,
   the browser's own image drag goes on. Apps such as xTool Studio take no file
   from a browser drag: drop it on the desktop first, or download it. */
function _onSlideMeDragStart(event) {
    if (!_slideMeFile.url) return;
    event.dataTransfer.setData('DownloadURL', 'image/svg+xml:' + _downloadFileName() + '.svg:' + _slideMeFile.url);
}

/* Short address of the configuration (only what differs from the defaults,
   from the server: render=5). The address bar follows it, so a link copied
   from the browser opens the same configuration; adding "&image" to it gives
   the svg alone. */
let _shortQuery = {src: '', query: null};

/** Short query of the configuration previewed by *src* (a render=4 url). */
async function _fetchShortQuery(src) {
    if (_shortQuery.src === src && _shortQuery.query !== null) return _shortQuery.query;
    const resp = await fetch(src.replace(/([?&])render=4\b/, '$1render=5'));
    if (!resp.ok) throw new Error('short query failed');
    _shortQuery = {src: src, query: await resp.text()};
    return _shortQuery.query;
}

/** Short url of the current configuration ("" when the preview is not ready). */
async function shortConfigUrl() {
    const img = document.getElementById('preview_img');
    if (!img || !/[?&]render=4\b/.test(img.src)) return '';
    const query = await _fetchShortQuery(img.src);
    const form = document.getElementById('arguments');
    return new URL(form.getAttribute('action') + (query ? '?' + query : ''), location.href).href;
}

function _syncAddress() {
    shortConfigUrl().then(url => {
        if (url) history.replaceState(history.state, '', url + location.hash);
    }).catch(() => {});
}

function _syncSlideMeIcon() {
    const img = document.getElementById('preview_img');
    const slideMe = document.getElementById('slide-me-icon');
    const wrap = document.getElementById('slide-me-wrap');
    if (!img || !slideMe || !wrap) return;
    slideMe.src = img.src;
    _keepSlideMeFile(img.src);
    if (/[?&]render=4\b/.test(img.src)) _syncAddress();
    // The stylesheet default is display:none -- '' would just clear the
    // inline style and fall back to that, so an explicit visible value is
    // needed here, not ''. Toggle the wrapper (not the <img> itself) so the
    // "Grab me" label shown/hidden with it stays in sync.
    wrap.style.display = img.src.endsWith('/nothing.png') ? 'none' : 'inline-flex';
}

/* ----------------------------------------------------------------
   Live "auto label" (MiniatureWorkshop's Text_text field)
   ----------------------------------------------------------------
   While the Auto_label checkbox is on (default), the server always uses
   the auto-generated caption regardless of what's in the box (see
   MiniatureWorkshop._default_label()/render() in Python) -- this mirrors
   that same computation into the field's real value (not just a
   placeholder) after every preview recalculation, so the box always shows
   real, editable text instead of starting empty, and stays in sync as the
   character/pet selection changes. Once Auto_label is unchecked, this
   stops touching the field so manual edits are never overwritten.
   No-op on generators that don't have these fields. */

function _updateAutoLabel() {
    const textField = document.getElementById('Text_text');
    const autoCheckbox = document.getElementById('Auto_label');
    if (!textField || (autoCheckbox && !autoCheckbox.checked)) return;
    textField.value = _autoLabel();
}

/** The caption the server makes from the chosen character and pets ('' without any). */
function _autoLabel() {
    const [characterName, pets] = _captionParts();
    let label = characterName || pets;
    if (characterName && pets) label = bxT('{character} with {pets}', {character: characterName, pets: pets});
    return label;
}

/** [main character's name, pets' names] as the drop-downs show them ('' when none). */
function _captionParts() {
    // The drop-downs show the translated names of the artwork: use them as they are.
    const selName = (id) => {
        const el = document.getElementById(id);
        if (!el || !el.value || el.value === 'none' || !el.selectedOptions.length) return '';
        return el.selectedOptions[0].textContent.trim();
    };
    const characterName = selName('Character_resource');
    const petNames = ['Pet_resource', 'Pet2_resource'].map(selName).filter(Boolean);
    let pets = petNames[0] || '';
    if (petNames.length === 2) pets = bxT('{first} and {second}', {first: petNames[0], second: petNames[1]});
    return [characterName, pets];
}

/** Keep both the <img> and the inline-svg preview at the same zoom level. */
function setPreviewZoom(scale) {
    const img = document.getElementById('preview_img');
    const inline = document.getElementById('preview_svg_inline');
    if (img) img.style.width = scale + '%';
    if (inline) inline.style.width = scale + '%';
}

function onPreviewFillToggleChange() {
    const cb = document.getElementById('preview-fill-toggle');
    previewFillEnabled = cb ? cb.checked : true;
    const img = document.getElementById('preview_img');
    const inline = document.getElementById('preview_svg_inline');
    if (!img || !inline) return;
    if (previewFillEnabled) {
        _loadInlinePreviewFill(img.src);
    } else {
        inline.style.display = 'none';
        inline.innerHTML = '';
        img.style.display = '';
    }
}

function _hexToRgbString(hex) {
    hex = hex.replace('#', '');
    const r = parseInt(hex.substring(0, 2), 16);
    const g = parseInt(hex.substring(2, 4), 16);
    const b = parseInt(hex.substring(4, 6), 16);
    return `rgb(${r},${g},${b})`;
}

/** Fill in every path whose stroke matches the current SOLID_FILL color. */
function _applySolidFillPreview(svgEl) {
    const overrides = (typeof loadColorSettings === 'function') ? loadColorSettings() : {};
    const hex = overrides['SOLID_FILL'] ||
        (typeof DEFAULT_ROLE_COLORS !== 'undefined' ? DEFAULT_ROLE_COLORS['SOLID_FILL'] : null);
    if (!hex) return;
    const targets = new Set([hex.toLowerCase(), _hexToRgbString(hex)]);
    svgEl.querySelectorAll('path[stroke]').forEach(p => {
        const stroke = p.getAttribute('stroke');
        if (stroke && targets.has(stroke.toLowerCase())) {
            p.setAttribute('fill', stroke);
        }
    });
}

/** Fetch the preview svg as text and inline it so its paths can be restyled. */
function _loadInlinePreviewFill(url) {
    if (!url || !previewFillEnabled) return;
    // Shared with the parts list (self.js): one request per preview.
    (typeof fetchPreviewSvg === 'function' ? fetchPreviewSvg(url) : fetch(url).then(r => r.text()))
        .then(text => {
            if (!previewFillEnabled) return; // toggled off while the fetch was in flight
            const img = document.getElementById('preview_img');
            const inline = document.getElementById('preview_svg_inline');
            if (!img || !inline) return;
            if (img.src !== url) return; // a newer preview was requested meanwhile
            inline.innerHTML = text;
            const svgEl = inline.querySelector('svg');
            if (!svgEl) return;
            svgEl.removeAttribute('width');
            svgEl.removeAttribute('height');
            svgEl.style.width = '100%';
            svgEl.style.height = 'auto';
            svgEl.style.display = 'block';
            _applySolidFillPreview(svgEl);
            inline.style.width = img.style.width || '100%';
            inline.style.display = '';
            img.style.display = 'none';
        })
        .catch(() => {}) // e.g. the initial nothing.png placeholder isn't an svg -- ignore
        .finally(() => {
            // Still loading when a newer preview was requested meanwhile.
            const img = document.getElementById('preview_img');
            if (!img || img.src === url) _hidePreviewLoading();
        });
}

/* ----------------------------------------------------------------
   Preview loading state
   ---------------------------------------------------------------- */

/** Wrap the global refreshPreview once so a suppress flag can mute it. */
function _wrapRefreshPreview() {
    if (window._refreshPreviewWrapped) return;
    const orig = window.refreshPreview;
    if (typeof orig !== 'function') return;
    window.refreshPreview = function () {
        if (window._suppressPreview) return;
        const img = document.getElementById('preview_img');
        const before = img ? img.src : null;
        _showPreviewLoading();
        orig.call(this);
        // Same url as before: the browser fires no load event, nothing to wait for.
        if (img && img.src === before) _hidePreviewLoading();
    };
    window._refreshPreviewWrapped = true;
}

/** Add the loading spinner overlay to the preview area. */
function _showPreviewLoading() {
    const preview = document.getElementById('preview');
    if (preview) preview.classList.add('is-loading');
}

/** Remove the loading spinner (called on img load or error). */
function _hidePreviewLoading() {
    const preview = document.getElementById('preview');
    if (preview) preview.classList.remove('is-loading');
}

/* Generator params JSON export / import */

function saveParamsAsJson() {
    const form = document.querySelector('#arguments');
    if (!form) return;
    const data = {};
    new FormData(form).forEach((value, key) => {
        if (key !== 'render' && key !== 'language') data[key] = value;
    });
    // Also capture unchecked checkboxes (FormData omits them)
    form.querySelectorAll('input[type="checkbox"]').forEach(cb => {
        if (!cb.checked) data[cb.name] = 'false';
    });
    const name = (window.location.pathname.split('/').pop() || 'generator').replace(/\W/g, '_');
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = name + '-params.json';
    a.click();
    URL.revokeObjectURL(a.href);
}

function loadParamsFromJson(input) {
    const file = input.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (e) => {
        try {
            const data = JSON.parse(e.target.result);
            // Show spinner immediately, suppress per-field refreshes,
            // then fire a single refresh once all fields are set.
            _showPreviewLoading();
            window._suppressPreview = true;
            _applyParamsData(data);
            window._suppressPreview = false;
            if (typeof refreshPreview === 'function') refreshPreview();
        } catch (_) {
            alert(bxT('Invalid JSON file.'));
        }
    };
    reader.readAsText(file);
    input.value = '';
}

/** Apply a plain {key: value} object to the #arguments form. */
function _applyParamsData(data) {
    const form = document.querySelector('#arguments');
    if (!form) return;
    for (const [key, value] of Object.entries(data)) {
        // BoolArg renders a hidden input + checkbox with the same name.
        // querySelector returns the hidden input first, so we must look for
        // the checkbox explicitly and prefer it when it exists.
        const cbEl = form.querySelector(`input[type="checkbox"][name="${CSS.escape(key)}"]`);
        const el   = cbEl || form.querySelector(`[name="${CSS.escape(key)}"]`);
        if (!el) continue;
        if (el.type === 'checkbox') {
            el.checked = (value === true || value === 'true' || value === '1' || value === 'on');
        } else {
            el.value = value;
        }
        el.dispatchEvent(new Event('change'));
    }
}

/**
 * Load a template preset by index from the server-inlined GENERATOR_TEMPLATES array.
 * Suppresses per-field refreshPreview calls, shows the spinner, then fires one refresh.
 */
function applyTemplatePreset(idx) {
    if (idx === '' || idx === null || idx === undefined) return;
    const tpl = (typeof GENERATOR_TEMPLATES !== 'undefined') && GENERATOR_TEMPLATES[parseInt(idx, 10)];
    if (!tpl) return;

    // Show spinner immediately
    _showPreviewLoading();

    // Suppress the per-field change→refreshPreview calls during bulk apply
    window._suppressPreview = true;
    _applyParamsData(tpl.data);
    window._suppressPreview = false;

    // Single refresh now that all fields are set
    if (typeof refreshPreview === 'function') refreshPreview();
}

function _bindTouchActionBar() {
    // Buttons in .touch-action-bar have data-render attribute
    document.querySelectorAll('.touch-action-btn[data-render]').forEach(btn => {
        btn.addEventListener('click', function() {
            const renderVal = this.dataset.render;
            const target    = this.dataset.target || '_blank';
            const form = document.querySelector('#arguments');
            if (!form) return;

            // URL button (render=0, _self): build URL client-side and append
            // #configuration so the hash is preserved across the page reload.
            if (renderVal === '0' && target === '_self') {
                shortConfigUrl().then(url => {
                    if (url) { window.location.href = url + '#configuration'; return; }
                    if (typeof injectColorHiddenFields === 'function') injectColorHiddenFields(form);
                    const params = new URLSearchParams(new FormData(form));
                    params.set('render', '0');
                    window.location.href = form.action + '?' + params.toString() + '#configuration';
                });
                return;
            }
            // Image link: the short address of the configuration, plus "&image".
            if (renderVal === 'image') {
                shortConfigUrl().then(url => {
                    if (url) window.open(url + (url.includes('?') ? '&' : '?') + 'image', '_blank');
                });
                return;
            }

            // Temporarily set render + formtarget on a hidden input and submit
            let ri = form.querySelector('input[name="render"][data-touch]');
            if (!ri) {
                ri = document.createElement('input');
                ri.type = 'hidden';
                ri.name = 'render';
                ri.setAttribute('data-touch', '1');
                form.appendChild(ri);
            }
            ri.value = renderVal;
            const prevTarget = form.target;
            form.target = target;

            // Inject color overrides (from self.js)
            if (typeof injectColorHiddenFields === 'function') injectColorHiddenFields(form);

            form.submit();
            form.target = prevTarget;
        });
    });
}

/* ----------------------------------------------------------------
   Artist step (Miniature Workshop)
   ----------------------------------------------------------------
   A generator with an "Artist" drop-down and an "Artist_gallery" checkbox
   starts on the artist step: only the artist drop-down is shown and the
   preview is a random patchwork of the artist's drawings. "Choose this
   artist" shows the whole form, its drawing drop-downs limited to that
   artist. Values of the drop-downs are "<artist>/<drawing>".
   No-op on generators without these fields. */

const ARTIST_RESOURCES = ['Character_resource', 'Pet_resource', 'Pet2_resource', 'Base_resource'];

function _artistOf(value) {
    const slash = (value || '').indexOf('/');
    return slash > 0 ? value.slice(0, slash) : '';
}

function _artistButton(label, onClick, cls) {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'stepper-btn artist-btn ' + cls;
    btn.textContent = label;
    btn.addEventListener('click', onClick);
    return btn;
}

function _initArtistPicker() {
    const artist = document.getElementById('Artist');
    const gallery = document.querySelector('input[type="checkbox"][name="Artist_gallery"]');
    if (!artist || !gallery) return;
    gallery.closest('tr').classList.add('artist-hidden-always');

    // An old link or saved file names drawings only: follow their artist.
    const character = document.getElementById('Character_resource');
    const fromCharacter = character ? _artistOf(character.value) : '';
    if (fromCharacter && fromCharacter !== artist.value
            && [...artist.options].some(o => o.value === fromCharacter)) {
        artist.value = fromCharacter;
    }

    // Artist step: a title above the drop-down, an icon button beside it to
    // choose the artist, the artist's profile below. Whole form: no artist
    // row, the breadcrumb leads back to the artist step.
    const cell = artist.closest('td');
    const heading = document.createElement('label');
    heading.className = 'artist-heading';
    heading.htmlFor = 'Artist';
    heading.textContent = bxT('Choose the artist');
    const choose = _artistButton('✓', () => _setArtistStep(true), 'artist-choose');
    choose.title = bxT('Choose this artist');
    choose.setAttribute('aria-label', choose.title);
    const pick = document.createElement('div');
    pick.className = 'artist-pick';
    cell.insertBefore(pick, artist);
    pick.append(artist, choose);
    cell.insertBefore(heading, pick);
    const info = document.createElement('div');
    info.className = 'artist-info';
    cell.appendChild(info);
    _initArtistBreadcrumb();
    artist.addEventListener('change', () => {
        _filterArtistDrawings(true);
        _showArtistInfo();
    });
    _filterArtistDrawings(false);
    _showArtistInfo();

    // Start on the artist step unless the link already picks a drawing.
    const picked = new URLSearchParams(location.search).has('Character_resource');
    // The server's random base is drawn once for every visitor: draw again.
    if (!picked) _pickRandomBase();
    _setArtistStep(picked, false);
}

/** "› Artist › <name>" after the generator in the breadcrumb: the artist step and the chosen artist. */
function _initArtistBreadcrumb() {
    const crumbs = document.querySelector('.gen-category-breadcrumb');
    if (!crumbs) return;
    const sep = () => {
        const span = document.createElement('span');
        span.className = 'gen-bc-sep';
        span.textContent = ' › ';
        return span;
    };
    const step = document.createElement('a');
    step.className = 'gen-bc-artist-step';
    step.href = '#configuration';
    step.textContent = bxT('Artist');
    step.addEventListener('click', event => {
        event.preventDefault();
        _setArtistStep(false);
    });
    const name = document.createElement('span');
    name.className = 'gen-bc-artist';
    const nameSep = sep();
    nameSep.classList.add('gen-bc-artist');
    crumbs.append(sep(), step, nameSep, name);
}

/** Breadcrumb in step with the form: the artist's name once chosen. */
function _updateArtistBreadcrumb(chosen) {
    const option = document.getElementById('Artist').selectedOptions[0];
    const name = document.querySelector('span.gen-bc-artist:not(.gen-bc-sep)');
    if (name) name.textContent = option ? option.textContent : '';
    document.querySelectorAll('.gen-bc-artist').forEach(el => { el.hidden = !chosen; });
    const step = document.querySelector('.gen-bc-artist-step');
    if (step) step.classList.toggle('gen-bc-current', !chosen);
}

/** A base of the chosen artist at random, '' (none) when it has none. */
function _pickRandomBase() {
    const select = document.getElementById('Base_resource');
    const artist = document.getElementById('Artist').value;
    if (!select) return;
    const mine = [...select.options].filter(o => o.value !== 'none' && _artistOf(o.value) === artist);
    if (mine.length) select.value = mine[Math.floor(Math.random() * mine.length)].value;
}

/** Show only the chosen artist's drawings; replace a selection of another artist. */
function _filterArtistDrawings(changed) {
    const artist = document.getElementById('Artist').value;
    for (const id of ARTIST_RESOURCES) {
        const select = document.getElementById(id);
        if (!select) continue;
        const mine = [];
        for (const option of select.options) {
            const keep = option.value === 'none' || _artistOf(option.value) === artist;
            option.hidden = option.disabled = !keep;
            if (keep && option.value !== 'none') mine.push(option);
        }
        if (!changed) continue;  // keep the drawings of a link until the artist changes
        // A base is always wanted: one of the artist's, even after an artist without any.
        if (id === 'Base_resource') {
            if (_artistOf(select.value) !== artist) _pickRandomBase();
            if (_artistOf(select.value) !== artist) select.value = 'none';
            continue;
        }
        if (_artistOf(select.value) === artist || select.value === 'none') continue;
        // A character, and a pet if there was one, at random; the second pet goes.
        let next = null;
        if (mine.length && (id === 'Character_resource' || id === 'Pet_resource')) {
            next = mine[Math.floor(Math.random() * mine.length)];
        }
        select.value = next ? next.value : 'none';
    }
}

/** chosen=false: artist step (drop-down and patchwork only); true: the whole form. */
function _setArtistStep(chosen, refresh = true) {
    const artist = document.getElementById('Artist');
    const gallery = document.querySelector('input[type="checkbox"][name="Artist_gallery"]');
    const artistRow = artist.closest('tr');
    const form = document.getElementById('arguments');
    form.classList.toggle('artist-step', !chosen);
    // Hide every row, table and heading that does not hold the artist drop-down.
    form.querySelectorAll('tr, table, h3, .settings-supergroup').forEach(el => {
        el.classList.toggle('artist-step-hidden', !chosen && !el.contains(artistRow));
    });
    // Whole form: the artist's group goes, the breadcrumb leads back to it.
    const artistTable = artistRow.closest('table');
    const artistTitle = artistTable.previousElementSibling;
    artistTable.classList.toggle('artist-hidden-in-form', chosen);
    if (artistTitle && artistTitle.matches('h3')) artistTitle.classList.toggle('artist-hidden-in-form', chosen);
    _updateArtistBreadcrumb(chosen);
    gallery.checked = !chosen;
    if (refresh && typeof refreshPreview === 'function') refreshPreview();
}

/* Patchworks rendered at build time, {artist: [url, ...]} (form data-artist-galleries):
   rendering one on the server takes seconds. */
let _artistGalleries = null;
const _artistGalleryPick = {};

/** Url of a pre-rendered patchwork to show as the preview, '' for a live render.
 *  Only on the artist step. The files are drawn with the default colors: with
 *  colors of their own, the visitor gets a recolored copy. */
function prebuiltPreviewUrl() {
    const form = document.getElementById('arguments');
    const artist = document.getElementById('Artist');
    if (!form || !artist || !form.classList.contains('artist-step')) return '';
    if (_artistGalleries === null) {
        try { _artistGalleries = JSON.parse(form.dataset.artistGalleries || '{}'); } catch (_) { _artistGalleries = {}; }
    }
    const urls = _artistGalleries[artist.value] || [];
    if (!urls.length) return '';
    // One patchwork per artist and page view: a refresh must not swap the picture.
    if (!(artist.value in _artistGalleryPick)) {
        const url = urls[Math.floor(Math.random() * urls.length)];
        _artistGalleryPick[artist.value] = new URL(url, location.href).href;  // absolute, as img.src
    }
    return _recoloredGallery(_artistGalleryPick[artist.value], loadColorSettings());
}

const _artistGalleryRecolored = {};  // "<url> <colors>" -> blob url, '' while it is made

/** *url* in the visitor's colors ({ROLE: '#rrggbb'}): a copy made in the browser,
 *  as asking the server for these colors means a full render. Returns *url*
 *  itself until the copy is ready, then refreshes the preview. */
function _recoloredGallery(url, overrides) {
    const swaps = {};
    for (const [role, hex] of Object.entries(overrides)) {
        const from = typeof DEFAULT_ROLE_COLORS !== 'undefined' ? DEFAULT_ROLE_COLORS[role] : null;
        if (from && /^#[0-9a-f]{6}$/i.test(hex)) swaps[_hexToRgbString(from)] = _hexToRgbString(hex);
    }
    if (!Object.keys(swaps).length) return url;
    const key = url + ' ' + JSON.stringify(swaps);
    if (key in _artistGalleryRecolored) return _artistGalleryRecolored[key] || url;
    _artistGalleryRecolored[key] = '';
    fetch(url)
        .then(resp => {
            if (!resp.ok) throw new Error('gallery failed');
            return resp.text();
        })
        .then(text => {
            // One pass, so two roles that swap their colors do not undo each other.
            const recolored = text.replace(/rgb\(\d+,\d+,\d+\)/g, color => swaps[color] || color);
            _artistGalleryRecolored[key] = URL.createObjectURL(new Blob([recolored], {type: 'image/svg+xml'}));
            refreshPreview();
        })
        .catch(() => {});  // the default colors stay on screen
    return url;
}

/** A pre-rendered patchwork that does not load: render it live from now on. */
function _onPreviewError() {
    const img = document.getElementById('preview_img');
    const failed = Object.values(_artistGalleryPick).includes(img.src);
    if (!failed) return;
    _artistGalleries = {};
    for (const key of Object.keys(_artistGalleryPick)) delete _artistGalleryPick[key];
    refreshPreview();
}

/* Logos of the sites an artist links to (static/artist-links/), by host. */
const ARTIST_LINK_LOGOS = {
    'makerworld.com': 'makerworld.png',
    'patreon.com': 'patreon.svg',
    'buymeacoffee.com': 'buymeacoffee.svg',
};

/** Url of the logo for *url*'s site, '' when there is none. */
function _artistLinkLogo(url) {
    let host = '';
    try { host = new URL(url).hostname.replace(/^www\./, ''); } catch (_) { return ''; }
    const file = ARTIST_LINK_LOGOS[host];
    const script = document.querySelector('script[src$="/generator.js"]');
    if (!file || !script) return '';
    return new URL('artist-links/' + file, script.src).href;
}

/** The profile of the chosen artist, under the drop-down. */
function _showArtistInfo() {
    const box = document.querySelector('.artist-info');
    const option = document.getElementById('Artist').selectedOptions[0];
    if (!box) return;
    box.replaceChildren();
    if (!option) return;
    let info = {};
    try { info = JSON.parse(option.dataset.info || '{}'); } catch (_) { /* no profile */ }
    if (info.bio) {
        const bio = document.createElement('p');
        bio.textContent = info.bio;
        box.appendChild(bio);
    }
    if (info.license) {
        const license = document.createElement('p');
        license.className = 'artist-license';
        license.textContent = bxT('License: {license}', {license: info.license});
        box.appendChild(license);
    }
    const links = Object.entries(info.links || {}).filter(([, url]) => /^https?:\/\//.test(url));
    if (links.length) {
        const list = document.createElement('ul');
        list.className = 'artist-links';
        for (const [label, url] of links) {
            const a = document.createElement('a');
            a.href = url;
            a.target = '_blank';
            a.rel = 'noopener';
            a.title = label;
            const logo = _artistLinkLogo(url);
            if (logo) {
                const img = document.createElement('img');
                img.src = logo;
                img.alt = label;
                a.appendChild(img);
            } else {
                a.textContent = label;
            }
            const item = document.createElement('li');
            item.appendChild(a);
            list.appendChild(item);
        }
        box.appendChild(list);
    }
}

/*** Batch ****************************************************************
   "Add to batch" keeps the short address of the configuration (see
   shortConfigUrl) in this browser, one list per generator. The batch is
   rendered by the server (render=6) in one svg, laid out on plates of the
   machine size. */

function _batchKey() {
    return 'boxes-batch-' + document.getElementById('arguments').getAttribute('action').replace(/^.*\//, '');
}

function _loadBatch() {
    try {
        const items = JSON.parse(localStorage.getItem(_batchKey()) || '[]');
        return Array.isArray(items) ? items : [];
    } catch (_) {
        return [];
    }
}

function _saveBatch(items) {
    try { localStorage.setItem(_batchKey(), JSON.stringify(items)); } catch (_) { }
    _renderBatch();
}

/** Name of the current configuration: its caption when it has one. */
function _batchLabel() {
    const text = document.querySelector('#arguments [name="Text_text"]');
    const label = text && text.value.trim().split('\n')[0];
    return label || document.getElementById('arguments').getAttribute('action').replace(/^.*\//, '');
}

function _batchStatus(text, isError) {
    const status = document.getElementById('batch-status');
    if (!status) return;
    status.textContent = text || '';
    status.classList.toggle('error', !!isError);
}

function _renderBatch() {
    const panel = document.getElementById('batch-panel');
    const list = document.getElementById('batch-list');
    if (!panel || !list) return;
    const items = _loadBatch();
    panel.hidden = items.length === 0;
    document.getElementById('batch-title').textContent = bxT('My batch ({count})', {count: items.length});
    list.innerHTML = '';
    items.forEach((item, index) => {
        const li = document.createElement('li');
        li.className = 'batch-item';
        const link = document.createElement('a');
        link.href = item.url + '#configuration';  // opens it in the form
        link.title = item.label;
        const img = document.createElement('img');
        img.loading = 'lazy';
        img.alt = '';
        img.src = item.url + (item.url.includes('?') ? '&' : '?') + 'image';
        const name = document.createElement('span');
        name.textContent = item.label;
        link.append(img, name);
        const remove = document.createElement('button');
        remove.type = 'button';
        remove.className = 'batch-remove';
        remove.textContent = '×';
        remove.title = remove.ariaLabel = bxT('Remove');
        remove.addEventListener('click', () => {
            const kept = _loadBatch();
            kept.splice(index, 1);
            _saveBatch(kept);
        });
        li.append(link, remove);
        list.appendChild(li);
    });
}

async function _addToBatch() {
    const url = await shortConfigUrl().catch(() => '');
    if (!url) return;
    const items = _loadBatch();
    items.push({url: url, label: _batchLabel()});
    _saveBatch(items);
    _batchStatus(bxT('Added to the batch ({count})', {count: items.length}));
}

async function _downloadBatch() {
    const items = _loadBatch();
    if (!items.length) return;
    const button = document.getElementById('batch-download');
    const machine = typeof loadMachineConfig === 'function' ? loadMachineConfig() : {w: 297, h: 210};
    button.disabled = true;
    _batchStatus(bxT('Generating {count} pieces…', {count: items.length}));
    try {
        const action = document.getElementById('arguments').getAttribute('action');
        const resp = await fetch(action + '?render=6', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                cards: items.map(item => new URL(item.url, location.href).search.slice(1)),
                w: machine.w, h: machine.h,
            }),
        });
        if (!resp.ok) throw new Error(await resp.text());
        const match = /filename="([^"]+)"/.exec(resp.headers.get('Content-Disposition') || '');
        const link = document.createElement('a');
        link.href = URL.createObjectURL(await resp.blob());
        link.download = match ? match[1] : 'batch.svg';
        document.body.appendChild(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(link.href), 60000);
        _batchStatus('');
    } catch (e) {
        _batchStatus(e.message, true);
    } finally {
        button.disabled = false;
    }
}

function _initBatch() {
    const add = document.getElementById('batch-add');
    if (!add) return;
    add.addEventListener('click', _addToBatch);
    document.getElementById('batch-download').addEventListener('click', _downloadBatch);
    document.getElementById('batch-clear').addEventListener('click', () => {
        if (confirm(bxT('Empty the batch?'))) _saveBatch([]);
    });
    _renderBatch();
}
