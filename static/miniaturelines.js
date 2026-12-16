/* ================================================================
   Boxes.py – Miniature lines page  (miniaturelines.js)

   Opens an svg file in the browser (it is never sent anywhere), lets the
   user drag a ground line and a "top of the head" line over it, and
   offers the same file with its two technical lines added:

     * the ground line, where the miniature stands;
     * a scale line of 10 cm, 50 cm, 1 m or 2 m, whose length follows from
       the real height typed in and the distance between the two lines.

   Colors and lengths come from boxes/Color.py through
   window.BOXES_TECHNICAL_LINES (see pages/miniature_lines.py).
   ================================================================ */

(function () {
    'use strict';

    const SVG_NS = 'http://www.w3.org/2000/svg';
    const TECH = window.BOXES_TECHNICAL_LINES;
    const TECH_COLORS = [TECH.ground].concat(TECH.scales.map(s => s.color));

    /** Everything about the opened file; null until one is opened. */
    let state = null;

    function el(id) { return document.getElementById(id); }

    function svgEl(name, attrs) {
        const node = document.createElementNS(SVG_NS, name);
        for (const [key, value] of Object.entries(attrs || {})) node.setAttribute(key, value);
        return node;
    }

    /** Stroke color of an element, from its style or its attribute, lower case. */
    function strokeOf(node) {
        const style = node.getAttribute('style') || '';
        const match = /(?:^|;)\s*stroke\s*:\s*([^;]+)/.exec(style);
        return ((match ? match[1] : node.getAttribute('stroke')) || '').trim().toLowerCase();
    }

    /** Remove the technical lines a file already has; returns the removed nodes. */
    function removeTechnicalLines(root) {
        const removed = [];
        root.querySelectorAll('path, line').forEach(node => {
            if (TECH_COLORS.includes(strokeOf(node))) {
                removed.push(node);
                node.remove();
            }
        });
        // The length written next to the scale line.
        root.querySelectorAll('text').forEach(node => {
            if (TECH_COLORS.includes((node.getAttribute('fill') || '').toLowerCase())) node.remove();
        });
        return removed;
    }

    /** Numbers of a "Mx,y Lx,y" path written by this page. */
    function lineCoords(node) {
        const numbers = (node.getAttribute('d') || '').match(/-?\d+(?:\.\d+)?/g);
        return numbers && numbers.length === 4 ? numbers.map(Number) : null;
    }

    /** Scale line to draw: the one asked for, else the longest not above the subject. */
    function chosenScale(realHeight) {
        const wanted = el('ml-scale').value;
        if (wanted !== 'auto') return TECH.scales.find(s => s.length === Number(wanted));
        const fitting = TECH.scales.filter(s => s.length <= realHeight);
        return fitting.length ? fitting[fitting.length - 1] : TECH.scales[0];
    }

    function realHeight() {
        const value = parseFloat(el('ml-height').value);
        return value > 0 ? value : null;
    }

    /** Where the subject's feet are: at the ground line or above it (margin
     *  of the cut outline, a subject that flies or stands on something). */
    function feetY() {
        return Math.min(state.feetY, state.groundY);
    }

    /** Top and bottom, in drawing units, of what is not a cut line: the
     *  drawing itself, without the margin of its cut outline. Null if none. */
    function drawingExtent(view) {
        const isCut = color => {
            const m = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(color || '');
            return !!m && parseInt(m[1], 16) > 200 && parseInt(m[2], 16) < 60 && parseInt(m[3], 16) < 60;
        };
        const paint = (node, name) => {
            const match = new RegExp('(?:^|;)\\s*' + name + '\\s*:\\s*([^;]+)').exec(node.getAttribute('style') || '');
            const value = ((match ? match[1] : node.getAttribute(name)) || '').trim().toLowerCase();
            return value === 'none' ? '' : value;
        };
        let top = Infinity, bottom = -Infinity;
        view.querySelectorAll('path, line, polygon, polyline, rect, circle, ellipse').forEach(node => {
            const color = paint(node, 'fill') || paint(node, 'stroke');
            if (!color || isCut(color)) return;
            const rect = node.getBoundingClientRect();
            if (!rect.height && !rect.width) return;
            top = Math.min(top, rect.top);
            bottom = Math.max(bottom, rect.bottom);
        });
        if (top === Infinity) return null;
        const toDrawing = view.getScreenCTM().inverse();
        const at = y => { const pt = view.createSVGPoint(); pt.x = 0; pt.y = y; return pt.matrixTransform(toDrawing).y; };
        return {top: at(top), bottom: at(bottom)};
    }

    /** Geometry of the scale line for the current state, or null. */
    function scaleLine() {
        const height = realHeight();
        const drawn = feetY() - state.topY;
        if (!height || drawn <= 0) return null;
        const scale = chosenScale(height);
        return {color: scale.color, label: scale.length >= 1 ? scale.length + ' m' : scale.length * 100 + ' cm',
                x: state.scaleX, y0: state.groundY, y1: state.groundY - drawn / height * scale.length,
                realHeight: height};
    }

    /* ---------------- file loading ---------------- */

    function showError(text) { el('ml-error').textContent = text; }

    function openFile(file) {
        showError('');
        file.text().then(text => {
            const doc = new DOMParser().parseFromString(text, 'image/svg+xml');
            const root = doc.documentElement;
            if (!root || root.nodeName !== 'svg' || doc.querySelector('parsererror')) {
                showError(bxT('This file is not a valid svg file.'));
                return;
            }
            load(doc, file.name);
        });
    }

    /** Open artwork of the Miniature Workshop by its "<kind>/<artist>/<name>" reference. */
    function openArtwork(reference) {
        if (!reference) return;
        showError('');
        fetch('miniaturelines?art=' + encodeURIComponent(reference))
            .then(response => response.ok ? response.text() : Promise.reject(new Error('not found')))
            .then(text => load(new DOMParser().parseFromString(text, 'image/svg+xml'), reference.split('/').pop() + '.svg'))
            .catch(() => showError(bxT('This file is not a valid svg file.')));
    }

    function load(doc, filename) {
        const previous = removeTechnicalLines(doc.documentElement);

        // The copy shown on screen: no scripts, no event handlers.
        const view = document.importNode(doc.documentElement, true);
        view.querySelectorAll('script, foreignObject').forEach(node => node.remove());
        view.querySelectorAll('*').forEach(node => {
            for (const attr of Array.from(node.attributes)) {
                if (attr.name.toLowerCase().startsWith('on')) node.removeAttribute(attr.name);
            }
        });

        const stage = el('ml-stage');
        stage.replaceChildren(view);
        if (!view.getAttribute('viewBox')) {
            view.setAttribute('viewBox', '0 0 ' + (parseFloat(view.getAttribute('width')) || 100) + ' '
                + (parseFloat(view.getAttribute('height')) || 100));
        }
        view.removeAttribute('width');
        view.removeAttribute('height');

        const box = view.getBBox();
        const viewBox = view.viewBox.baseVal;
        const unit = Math.max(viewBox.width, viewBox.height) / 100;
        state = {
            doc: doc, view: view, filename: filename, unit: unit,
            groundY: box.y + box.height, groundX0: box.x + box.width * 0.2, groundX1: box.x + box.width * 0.8,
            topY: box.y, left: box.x, right: box.x + box.width,
            feetY: box.y + box.height,
            scaleX: box.x + box.width + 3 * unit,
            box: box, fileBox: {x: viewBox.x, y: viewBox.y, width: viewBox.width, height: viewBox.height},
        };

        // Head and feet start on the drawing itself, inside the margin of its cut outline.
        const extent = drawingExtent(view);
        if (extent && extent.bottom > extent.top) {
            state.topY = extent.top;
            state.feetY = extent.bottom;
        }

        // A file edited here before: start from its lines.
        for (const node of previous) {
            const coords = lineCoords(node);
            if (!coords) continue;
            if (node.getAttribute('data-boxes-technical') === 'ground') {
                state.groundX0 = Math.min(coords[0], coords[2]);
                state.groundX1 = Math.max(coords[0], coords[2]);
                state.groundY = coords[1];
            } else if (node.getAttribute('data-boxes-technical') === 'scale') {
                const height = parseFloat(node.getAttribute('data-real-height'));
                const length = parseFloat(node.getAttribute('data-real-length'));
                if (height > 0 && length > 0) {
                    el('ml-height').value = String(height);
                    el('ml-scale').value = String(length);
                    const feet = parseFloat(node.getAttribute('data-feet'));
                    state.feetY = isNaN(feet) ? coords[1] : feet;
                    state.topY = (isNaN(feet) ? coords[1] : feet) - Math.abs(coords[3] - coords[1]) / length * height;
                }
            }
        }

        buildOverlay();
        el('ml-filename').textContent = filename;
        el('ml-download').disabled = false;
        frame();
    }

    /** Fit the view to the drawing plus its lines and handles, then redraw.
     *  Not called while dragging: the drawing must not move under the finger. */
    function frame() {
        if (!state) return;
        const s = state;
        const pad = 6 * s.unit;
        const scale = scaleLine();
        const left = Math.min(s.fileBox.x, s.box.x, s.groundX0);
        const right = Math.max(s.fileBox.x + s.fileBox.width, s.scaleX + 12 * s.unit, s.groundX1);  // room for the label
        const top = Math.min(s.fileBox.y, s.box.y, s.topY, scale ? scale.y1 : s.topY);
        const bottom = Math.max(s.fileBox.y + s.fileBox.height, s.box.y + s.box.height, s.groundY);
        s.view.setAttribute('viewBox', [left - pad, top - pad, right - left + 2 * pad, bottom - top + 2 * pad].join(' '));
        update();
    }

    /* ---------------- overlay ---------------- */

    function buildOverlay() {
        const u = state.unit;
        const overlay = svgEl('g', {id: 'ml-overlay'});
        const line = (id, extra) => svgEl('line', Object.assign({id: id, 'stroke-width': 0.6 * u, 'stroke-linecap': 'round'}, extra));
        // Wide transparent lines are the touch targets of the thin visible ones.
        const grip = (id, cls) => svgEl('line', {id: id, class: cls, stroke: 'transparent', 'stroke-width': 6 * u});

        overlay.append(
            line('ml-top', {stroke: TECH.ground, 'stroke-dasharray': 2 * u + ' ' + 2 * u}),
            line('ml-feetline', {stroke: TECH.ground, 'stroke-dasharray': 0.6 * u + ' ' + 1.6 * u}),
            line('ml-ground', {stroke: TECH.ground, 'stroke-linecap': 'butt'}),
            line('ml-scaleline', {}),
            svgEl('text', {id: 'ml-scalelabel', 'font-family': 'sans-serif', 'font-size': 3 * u}),
            grip('ml-top-grip', 'ml-handle'),
            grip('ml-feet-grip', 'ml-handle'),
            grip('ml-ground-grip', 'ml-handle'),
            // The ends of the ground line: a small tick shows exactly where it stops.
            line('ml-tick0', {stroke: TECH.ground, 'stroke-linecap': 'butt'}),
            line('ml-tick1', {stroke: TECH.ground, 'stroke-linecap': 'butt'}),
            grip('ml-end0', 'ml-handle-end'),
            grip('ml-end1', 'ml-handle-end'),
        );
        state.view.append(overlay);

        drag(overlay.querySelector('#ml-top-grip'), p => { state.topY = Math.min(p.y, feetY() - state.unit); });
        drag(overlay.querySelector('#ml-feet-grip'), p => {
            state.feetY = Math.min(Math.max(p.y, state.topY + state.unit), state.groundY);
        });
        drag(overlay.querySelector('#ml-ground-grip'), p => { state.groundY = Math.max(p.y, state.topY + state.unit); });
        drag(overlay.querySelector('#ml-end0'), p => {
            state.groundX0 = Math.min(p.x, state.groundX1 - state.unit);
            state.groundY = Math.max(p.y, state.topY + state.unit);
        });
        drag(overlay.querySelector('#ml-end1'), p => {
            state.groundX1 = Math.max(p.x, state.groundX0 + state.unit);
            state.groundY = Math.max(p.y, state.topY + state.unit);
        });
    }

    /** Call move({x, y}) in drawing units while *handle* is dragged. */
    function drag(handle, move) {
        const toDrawing = event => {
            const point = state.view.createSVGPoint();
            point.x = event.clientX;
            point.y = event.clientY;
            return point.matrixTransform(state.view.getScreenCTM().inverse());
        };
        handle.addEventListener('pointerdown', event => {
            handle.setPointerCapture(event.pointerId);
            event.preventDefault();
        });
        handle.addEventListener('pointermove', event => {
            if (!handle.hasPointerCapture(event.pointerId)) return;
            move(toDrawing(event));
            update();
        });
        handle.addEventListener('pointerup', frame);
    }

    function setLine(id, x0, y0, x1, y1) {
        const node = state.view.querySelector('#' + id);
        node.setAttribute('x1', x0); node.setAttribute('y1', y0);
        node.setAttribute('x2', x1); node.setAttribute('y2', y1);
        return node;
    }

    /** Redraw the overlay and the size hint from the state. */
    function update() {
        if (!state) return;
        const s = state;
        setLine('ml-ground', s.groundX0, s.groundY, s.groundX1, s.groundY);
        setLine('ml-ground-grip', s.groundX0, s.groundY, s.groundX1, s.groundY);
        setLine('ml-top', s.left, s.topY, s.scaleX + 2 * s.unit, s.topY);
        setLine('ml-top-grip', s.left, s.topY, s.scaleX + 2 * s.unit, s.topY);
        const feet = feetY();
        setLine('ml-feetline', s.left, feet, s.scaleX + 2 * s.unit, feet);
        setLine('ml-feet-grip', s.left, feet, s.scaleX + 2 * s.unit, feet);
        const tick = 2 * s.unit;
        setLine('ml-tick0', s.groundX0, s.groundY - tick, s.groundX0, s.groundY + tick);
        setLine('ml-tick1', s.groundX1, s.groundY - tick, s.groundX1, s.groundY + tick);
        setLine('ml-end0', s.groundX0, s.groundY - tick, s.groundX0, s.groundY + tick);
        setLine('ml-end1', s.groundX1, s.groundY - tick, s.groundX1, s.groundY + tick);

        const scale = scaleLine();
        const node = s.view.querySelector('#ml-scaleline');
        if (scale) {
            setLine('ml-scaleline', scale.x, scale.y0, scale.x, scale.y1).setAttribute('stroke', scale.color);
            const label = s.view.querySelector('#ml-scalelabel');
            label.textContent = scale.label;
            label.setAttribute('x', scale.x + s.unit);
            label.setAttribute('y', (scale.y0 + scale.y1) / 2);
            label.setAttribute('fill', scale.color);
            node.style.display = '';
            el('ml-info').textContent = bxT('At the 28 mm scale this miniature will be {height} mm tall.',
                {height: (scale.realHeight * TECH.mmPerMeter).toFixed(1)});
        } else {
            node.style.display = 'none';
            s.view.querySelector('#ml-scalelabel').textContent = '';
            el('ml-info').textContent = '';
        }
        el('ml-download').disabled = !scale;
    }

    /* ---------------- download ---------------- */

    function round(value) { return Math.round(value * 1000) / 1000; }

    /** The opened file with its two technical lines, as svg text (null if incomplete). */
    function output() {
        const scale = state && scaleLine();
        if (!scale) return null;
        const s = state;
        const out = s.doc.cloneNode(true);
        const root = out.documentElement;
        const width = 0.3 * s.unit;
        const path = (kind, color, x0, y0, x1, y1) => {
            const node = out.createElementNS(SVG_NS, 'path');
            node.setAttribute('d', 'M' + round(x0) + ',' + round(y0) + ' L' + round(x1) + ',' + round(y1));
            node.setAttribute('fill', 'none');
            node.setAttribute('stroke', color);
            node.setAttribute('stroke-width', String(round(width)));
            node.setAttribute('data-boxes-technical', kind);
            return node;
        };
        const ground = path('ground', TECH.ground, s.groundX0, s.groundY, s.groundX1, s.groundY);
        const line = path('scale', scale.color, scale.x, scale.y0, scale.x, scale.y1);
        line.setAttribute('data-real-height', String(scale.realHeight));
        line.setAttribute('data-real-length', String(chosenScale(scale.realHeight).length));
        line.setAttribute('data-feet', String(round(feetY())));
        // Its length in words, in the same color: never read by the generator.
        const label = out.createElementNS(SVG_NS, 'text');
        label.textContent = scale.label;
        label.setAttribute('x', String(round(scale.x + s.unit)));
        label.setAttribute('y', String(round((scale.y0 + scale.y1) / 2)));
        label.setAttribute('fill', scale.color);
        label.setAttribute('font-family', 'sans-serif');
        label.setAttribute('font-size', String(round(3 * s.unit)));
        label.setAttribute('data-boxes-technical', 'label');
        root.append('\n', ground, '\n', line, '\n', label, '\n');
        return new XMLSerializer().serializeToString(out);
    }

    async function download() {
        const text = output();
        if (!text) return;
        const s = state;
        const blob = new Blob([text], {type: 'image/svg+xml'});
        // Where the browser can (Chrome, Edge), ask where to save: picking the
        // original file replaces it, instead of a download named "name (1).svg".
        if (window.showSaveFilePicker) {
            try {
                const handle = await window.showSaveFilePicker({
                    id: 'miniature-artwork',
                    suggestedName: s.filename,
                    types: [{description: 'SVG', accept: {'image/svg+xml': ['.svg']}}],
                });
                const writable = await handle.createWritable();
                await writable.write(blob);
                await writable.close();
                return;
            } catch (error) {
                if (error.name === 'AbortError') return;   // dialog cancelled
                // anything else: fall back to a plain download
            }
        }
        const link = document.createElement('a');
        link.href = URL.createObjectURL(blob);
        link.download = s.filename;
        link.click();
        URL.revokeObjectURL(link.href);
    }

    document.addEventListener('DOMContentLoaded', () => {
        el('ml-file').addEventListener('change', event => {
            if (event.target.files[0]) openFile(event.target.files[0]);
            event.target.value = '';
        });
        // The height is typed, or taken from the catalogue: its drop-down
        // and the guide on the side are two views of the same list.
        const pickSubject = index => {
            el('ml-catalogue').value = index;
            document.querySelectorAll('.ml-species-button').forEach(b => b.classList.toggle('is-active', b.dataset.index === index));
        };
        el('ml-height').addEventListener('input', () => {
            pickSubject('');
            frame();
        });
        el('ml-catalogue').addEventListener('change', event => {
            const option = event.target.selectedOptions[0];
            if (option.dataset.height) el('ml-height').value = option.dataset.height;
            pickSubject(event.target.value);
            frame();
        });
        el('ml-scale').addEventListener('change', frame);
        el('ml-download').addEventListener('click', download);
        el('ml-artwork').addEventListener('change', event => openArtwork(event.target.value));
        // The full artwork list as the server gave it; the filter shows a part of it.
        // (The list is rebuilt: hiding <option>s does not work in every browser.)
        const allGroups = Array.from(el('ml-artwork').querySelectorAll('optgroup')).map(group => group.cloneNode(true));
        const allOptions = () => allGroups.flatMap(group => Array.from(group.children));
        // Artist and kind ('' = all) narrow the list and the "next without lines" button.
        const inScope = option => (!el('ml-artist-filter').value || option.dataset.artist === el('ml-artist-filter').value)
            && (!el('ml-kind-filter').value || option.dataset.kind === el('ml-kind-filter').value);
        const applyFilter = () => {
            const select = el('ml-artwork');
            const current = select.value;
            const wanted = el('ml-filter').value;   // "all", "todo" or "done"
            select.querySelectorAll('optgroup').forEach(group => group.remove());
            for (const group of allGroups) {
                const copy = group.cloneNode(false);
                for (const option of group.children) {
                    const done = !!option.dataset.done;
                    const shown = inScope(option) && (wanted === 'all' || (wanted === 'done') === done);
                    if (shown || option.value === current) {
                        copy.append(option.cloneNode(true));
                    }
                }
                if (copy.children.length) select.append(copy);
            }
            select.value = current;
        };
        ['ml-filter', 'ml-artist-filter', 'ml-kind-filter'].forEach(id => el(id).addEventListener('change', applyFilter));
        el('ml-next').addEventListener('click', () => {
            // First artwork after the current one that has no lines yet.
            const options = allOptions().filter(o => inScope(o) || o.value === el('ml-artwork').value);
            const from = options.findIndex(o => o.value === el('ml-artwork').value) + 1;
            const next = options.slice(from).concat(options.slice(0, from)).find(o => !o.dataset.done);
            if (next) {
                el('ml-artwork').value = next.value;
                if (el('ml-artwork').value !== next.value) {   // filtered out: show everything
                    el('ml-filter').value = 'all';
                    applyFilter();
                    el('ml-artwork').value = next.value;
                }
                openArtwork(next.value);
            }
        });
        document.querySelectorAll('.ml-species-button').forEach(button => {
            button.addEventListener('click', () => {
                el('ml-height').value = button.dataset.height;
                pickSubject(button.dataset.index);
                frame();
            });
        });
    });

    // For tests and for other pages that would hand a file over.
    window.miniatureLines = {load: (text, name) => load(new DOMParser().parseFromString(text, 'image/svg+xml'), name),
                             state: () => state, scaleLine: () => state && scaleLine(), output: output};
})();
