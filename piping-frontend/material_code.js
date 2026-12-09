/* material_code.js -- live 12-digit material code panel for pipe_metallic_mdm_v5.html
   Add ONE script tag with src="material_code.js" at the end of the page, just before the closing body tag.
   It reads the same dropdowns the page already has, calls the backend and shows the code. */
(function () {
  'use strict';

  var FIELDS = { spec: 'f-spec', grade: 'f-grade', nps: 'f-nps', schedule: 'f-sch',
                 mfg: 'f-mfg', end: 'f-end', svc: 'f-svc' };
  var WATCH = Object.keys(FIELDS).map(function (k) { return FIELDS[k]; }).concat(['f-dstd']);
  var NAMES = ['Spec', 'Grade', 'NPS', 'Schedule', 'Process+end', 'Service'];

  /* backend address = the one the page already uses for the dropdown lists */
  var BASE = (typeof LOV_URL === 'string' ? LOV_URL : 'http://localhost:8000/api/lov').replace(/\/api\/lov.*$/, '');
  var API = BASE + '/api/material-code';

  var state = { last: null, timer: null, seq: 0 };

  function el(id) { return document.getElementById(id); }
  function headers() {
    var h = { 'Content-Type': 'application/json' };
    try { var t = localStorage.getItem('token'); if (t) h.Authorization = 'Bearer ' + t; } catch (e) {}
    return h;
  }
  function api(path, opts) {
    return fetch(API + path, Object.assign({ headers: headers() }, opts || {})).then(function (r) {
      return r.json().then(function (d) { return { ok: r.ok, status: r.status, data: d }; });
    });
  }
  function selection() {
    var s = {};
    Object.keys(FIELDS).forEach(function (k) { var e = el(FIELDS[k]); s[k] = e && e.value ? e.value : null; });
    var d = el('f-dstd'); s.design_standard = d && d.value ? d.value : null;
    return s;
  }
  function text(node, t) { node.textContent = t; return node; }
  function make(tag, cls, t) { var n = document.createElement(tag); if (cls) n.className = cls; if (t != null) n.textContent = t; return n; }

  /* ---------------- panel ---------------- */
  function css() {
    var c = document.createElement('style');
    c.textContent =
      '#mc-panel{background:#fff;border:1px solid var(--line,#d3dbe0);border-left:4px solid var(--sig,#e3b505);border-radius:4px;padding:11px 12px;margin-bottom:14px}' +
      '#mc-panel .mc-h{font-size:12px;font-weight:600;color:var(--ink,#14232e);margin-bottom:8px;display:flex;justify-content:space-between;align-items:center}' +
      '#mc-code{display:flex;gap:4px;flex-wrap:wrap;font-family:"IBM Plex Mono",monospace;margin-bottom:6px}' +
      '#mc-code .mc-pair{flex:1 1 0;min-width:38px;text-align:center;border:1px solid var(--line,#d3dbe0);border-radius:3px;padding:4px 2px 3px;background:var(--soft,#f4f6f8)}' +
      '#mc-code .mc-d{font-size:15px;font-weight:600;letter-spacing:.05em;color:var(--ink,#14232e)}' +
      '#mc-code .mc-pair.empty .mc-d{color:var(--faint,#8a98a3)}' +
      '#mc-code .mc-n{font-size:9px;color:var(--mute,#5b6b76);margin-top:1px;white-space:nowrap}' +
      '#mc-status{font-size:11px;font-weight:600;margin:4px 0}' +
      '#mc-status.new{color:#1f7a5c}#mc-status.exists{color:var(--steel-d,#1c4258)}#mc-status.wait{color:var(--faint,#8a98a3);font-weight:500}' +
      '#mc-msgs{margin:0 0 6px;padding:0;list-style:none;font-size:11px;line-height:1.45}' +
      '#mc-msgs li{padding:3px 6px;border-radius:3px;margin-bottom:3px}' +
      '#mc-msgs .err{background:#fbe3e0;color:#8f2a22}#mc-msgs .warn{background:#fdf1d6;color:#7a5200}#mc-msgs .ok{background:#dff1e9;color:#14573f}' +
      '#mc-desc{font-size:11px;color:var(--mute,#5b6b76);margin-bottom:7px;word-break:break-word}' +
      '#mc-panel .mc-row{display:flex;gap:6px;margin-top:6px}' +
      '#mc-panel button{font:inherit;font-size:11.5px;border-radius:4px;padding:5px 10px;cursor:pointer;border:1px solid #c3ccd2;background:#fff;color:var(--ink,#14232e)}' +
      '#mc-panel button.pri{background:var(--steel,#2b5d7a);border-color:var(--steel,#2b5d7a);color:#fff}' +
      '#mc-panel button:disabled{opacity:.45;cursor:not-allowed}' +
      '#mc-dec{flex:1;min-width:0;font:inherit;font-family:"IBM Plex Mono",monospace;font-size:12px;padding:5px 7px;border:1px solid #c3ccd2;border-radius:4px}';
    document.head.appendChild(c);
  }

  function build() {
    var host = el('rule-panel') || document.body;
    var p = make('div'); p.id = 'mc-panel';
    var h = make('div', 'mc-h'); h.appendChild(make('span', '', 'Material code (12 digits)'));
    p.appendChild(h);
    var code = make('div'); code.id = 'mc-code'; p.appendChild(code);
    var st = make('div', 'wait', 'Select the fields to build the code'); st.id = 'mc-status'; p.appendChild(st);
    var ms = make('ul'); ms.id = 'mc-msgs'; p.appendChild(ms);
    var ds = make('div'); ds.id = 'mc-desc'; p.appendChild(ds);

    var r1 = make('div', 'mc-row');
    var copy = make('button', '', 'Copy'); copy.id = 'mc-copy'; copy.disabled = true;
    var save = make('button', 'pri', 'Save to catalogue'); save.id = 'mc-save'; save.disabled = true;
    r1.appendChild(copy); r1.appendChild(save); p.appendChild(r1);

    var r2 = make('div', 'mc-row');
    var dec = make('input'); dec.id = 'mc-dec'; dec.maxLength = 12; dec.placeholder = 'Paste a code to decode';
    dec.setAttribute('inputmode', 'numeric'); dec.setAttribute('aria-label', 'Material code to decode');
    var db = make('button', '', 'Decode'); db.id = 'mc-decbtn';
    r2.appendChild(dec); r2.appendChild(db); p.appendChild(r2);

    host.insertBefore(p, host.firstChild);
    copy.addEventListener('click', onCopy);
    save.addEventListener('click', onSave);
    db.addEventListener('click', onDecode);
    dec.addEventListener('keydown', function (e) { if (e.key === 'Enter') onDecode(); });
  }

  function render(r) {
    state.last = r;
    var box = el('mc-code'); box.textContent = '';
    r.pairs.forEach(function (pr, i) {
      var cell = make('div', 'mc-pair' + (pr.digits.indexOf('_') >= 0 ? ' empty' : ''));
      cell.title = pr.name + (pr.text ? ': ' + pr.text : '') + ' (digits ' + pr.pos + ')';
      cell.appendChild(make('div', 'mc-d', pr.digits));
      cell.appendChild(make('div', 'mc-n', NAMES[i]));
      box.appendChild(cell);
    });
    var st = el('mc-status');
    if (r.complete && r.exists) { st.className = 'exists'; text(st, 'Already in catalogue: ' + r.item.item_code); }
    else if (r.complete) { st.className = 'new'; text(st, 'New code, not in the catalogue yet'); }
    else if (r.errors.length) { st.className = 'wait'; text(st, 'Code cannot be created'); }
    else { st.className = 'wait'; text(st, 'Select the fields to build the code'); }

    var ms = el('mc-msgs'); ms.textContent = '';
    r.errors.forEach(function (m) { ms.appendChild(make('li', 'err', m)); });
    r.warnings.forEach(function (m) { ms.appendChild(make('li', 'warn', m)); });
    text(el('mc-desc'), r.short_desc || '');
    el('mc-copy').disabled = !r.complete;
    el('mc-save').disabled = !(r.complete && !r.exists);
  }

  function flash(kind, msg) {
    var ms = el('mc-msgs'); ms.textContent = '';
    ms.appendChild(make('li', kind, msg));
  }

  /* ---------------- actions ---------------- */
  function refresh() {
    var my = ++state.seq;
    api('/generate', { method: 'POST', body: JSON.stringify(selection()) }).then(function (res) {
      if (my !== state.seq) return;                       /* a newer request is already running */
      if (res.ok) render(res.data);
      else flash('err', res.status === 401 ? 'Sign in again to build codes.' : 'Could not build the code.');
    }).catch(function () { if (my === state.seq) flash('err', 'Cannot reach the server for the material code.'); });
  }
  function schedule() { clearTimeout(state.timer); state.timer = setTimeout(refresh, 200); }

  function onCopy() {
    if (!state.last || !state.last.code) return;
    var code = state.last.code, b = el('mc-copy');
    function done() { b.textContent = 'Copied'; setTimeout(function () { b.textContent = 'Copy'; }, 1200); }
    if (navigator.clipboard) navigator.clipboard.writeText(code).then(done, done); else done();
  }

  function onSave() {
    var b = el('mc-save'); b.disabled = true;
    api('/save', { method: 'POST', body: JSON.stringify(selection()) }).then(function (res) {
      if (res.ok) { render(res.data); flash('ok', res.data.created ? 'Saved to the catalogue.' : 'This code was already in the catalogue.'); }
      else { var d = res.data && res.data.detail; flash('err', (d && d.errors ? d.errors.join(' ') : 'Could not save.')); b.disabled = false; }
    }).catch(function () { flash('err', 'Cannot reach the server.'); b.disabled = false; });
  }

  /* fill the page's dropdowns in the order the page's own rules expect */
  function setVal(id, v) {
    var e = el(id); if (!e) return;
    e.value = v == null ? '' : v;
    e.dispatchEvent(new Event('change', { bubbles: true }));
  }
  function onDecode() {
    var c = el('mc-dec').value.replace(/\s+/g, '');
    if (!/^\d{12}$/.test(c)) { flash('err', 'A material code has exactly 12 digits.'); return; }
    api('/' + c + '/decode').then(function (res) {
      if (!res.ok) {
        var d = res.data && res.data.detail;
        flash('err', Array.isArray(d && d.errors) ? d.errors.join(' ') : (typeof d === 'string' ? d : 'Could not decode.'));
        return;
      }
      var f = res.data.fields;
      setVal('f-spec', f.spec);                            /* loads the grade list */
      setVal('f-grade', f.grade);
      setVal('f-nps', f.nps); setVal('f-sch', f.schedule);
      setVal('f-mfg', f.mfg); setVal('f-end', f.end); setVal('f-svc', f.svc);
      render(res.data);
    }).catch(function () { flash('err', 'Cannot reach the server.'); });
  }

  /* ---------------- start ---------------- */
  function init() {
    css(); build();
    WATCH.forEach(function (id) { var e = el(id); if (e) e.addEventListener('change', schedule); });
    /* the page's "Reset all" button */
    if (typeof window.doReset === 'function') {
      var orig = window.doReset;
      window.doReset = function () { var r = orig.apply(this, arguments); schedule(); return r; };
    }
    /* dropdown lists arrive after the page loads; refresh once they are in */
    setTimeout(refresh, 600);
    refresh();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
