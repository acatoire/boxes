/* ================================================================
   Boxes.py – Materials editor of the machine page  (materials_editor.js)
   Edit the names and prices (€/m²) of the materials used for the cost
   estimate. The dialog markup lives in templates/machine.html, the look in
   machine.css; storage (loadMaterials / saveMaterials) is in self.js.
   Based on the material editor contributed by walterheisenberg (PR #33).
   ================================================================ */

function _materialRows() {
    return document.getElementById('material-editor-rows');
}

function _materialMessage(text) {
    document.getElementById('material-editor-msg').textContent = text || '';
}

/** Append one editable row (empty when *mat* is omitted) and return it. */
function addMaterialRow(mat) {
    const tpl = document.getElementById('material-editor-row');
    const tr = tpl.content.firstElementChild.cloneNode(true);
    mat = mat || {};
    tr.dataset.id = mat.id || '';
    tr.querySelector('.mat-label').value = mat.label || '';
    tr.querySelector('.mat-price').value = mat.price_per_m2 === undefined ? '' : String(mat.price_per_m2);
    tr.querySelector('.mat-remove').addEventListener('click', () => tr.remove());
    _materialRows().appendChild(tr);
    if (!mat.label) tr.querySelector('.mat-label').focus();
    return tr;
}

function _fillMaterialRows(list) {
    _materialRows().innerHTML = '';
    for (const m of list) addMaterialRow(m);
    _materialMessage('');
}

function _slugify(text) {
    const s = String(text).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')
        .replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
    return s || 'material';
}

/** Return *base* (or base-2, base-3…) not in *used*, and mark it used. */
function _uniqueMaterialId(base, used) {
    let id = base;
    for (let n = 2; used.has(id); n++) id = base + '-' + n;
    used.add(id);
    return id;
}

/** Read the rows: {list} or {error}. Fully empty rows are ignored. */
function collectMaterialRows() {
    const items = [];
    const bad = [];
    _materialRows().querySelectorAll('tr').forEach((tr, i) => {
        const nameEl = tr.querySelector('.mat-label');
        const priceEl = tr.querySelector('.mat-price');
        const label = nameEl.value.trim();
        const priceText = priceEl.value.trim().replace(',', '.');
        nameEl.classList.remove('ms-invalid');
        priceEl.classList.remove('ms-invalid');
        if (!label && !priceText) return;
        const price = Number(priceText);
        const priceOk = priceText !== '' && isFinite(price) && price >= 0;
        nameEl.classList.toggle('ms-invalid', !label);
        priceEl.classList.toggle('ms-invalid', !priceOk);
        if (!label || !priceOk) {
            bad.push(i + 1);
            return;
        }
        items.push({id: tr.dataset.id, label: label, price_per_m2: price});
    });
    if (bad.length) {
        return {error: bxT('Enter a name and a price (0 or more) in row {rows}.', {rows: bad.join(', ')})};
    }
    const used = new Set();
    const list = items.map(it => Object.assign(it, {
        id: it.id && !used.has(it.id) ? _uniqueMaterialId(it.id, used) : _uniqueMaterialId(_slugify(it.label), used),
    }));
    return {list: list};
}

function openMaterialEditor() {
    _fillMaterialRows(MATERIALS);
    document.getElementById('material-editor').classList.add('th-modal-open');
    const first = _materialRows().querySelector('.mat-label');
    if (first) first.focus();
}

function closeMaterialEditor() {
    const el = document.getElementById('material-editor');
    if (el) el.classList.remove('th-modal-open');
}

function resetMaterialRows() {
    if (confirm(bxT('Put the default materials back in the list? Nothing is saved until you press Save.'))) {
        _fillMaterialRows(DEFAULT_MATERIALS);
    }
}

function exportMaterials() {
    const res = collectMaterialRows();
    if (res.error) return _materialMessage(res.error);
    _materialMessage('');
    const blob = new Blob([JSON.stringify(res.list, null, 2)], {type: 'application/json'});
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'boxes-materials.json';
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 0);
}

function importMaterialsFile(input) {
    const file = input.files[0];
    input.value = '';
    if (!file) return;
    const reader = new FileReader();
    reader.onload = e => {
        let list = [];
        try {
            list = cleanMaterialList(JSON.parse(e.target.result));
        } catch (_) {
        }
        if (list.length) _fillMaterialRows(list);
        else _materialMessage(bxT('The file does not contain a valid list of materials.'));
    };
    reader.readAsText(file);
}

function saveMaterialEditor() {
    const res = collectMaterialRows();
    if (res.error) return _materialMessage(res.error);
    const same = JSON.stringify(res.list) === JSON.stringify(DEFAULT_MATERIALS);
    if (!saveMaterials(same ? null : res.list)) {
        return _materialMessage(bxT('Could not save in this browser (storage not available).'));
    }
    // Drop the selected material if it was removed, then redraw the machine page.
    const cfg = loadMachineConfig();
    const matSel = document.getElementById('machine-material');
    const current = MATERIALS.some(m => m.id === cfg.material) ? cfg.material : '';
    if (current !== cfg.material) saveMachineConfig(cfg.w, cfg.h, current, cfg.margin_coef);
    if (matSel) fillMaterialSelect(matSel, current);
    if (typeof initMachineRadios === 'function') initMachineRadios();
    closeMaterialEditor();
}

document.addEventListener('keydown', e => {
    if (e.key === 'Escape') closeMaterialEditor();
});
