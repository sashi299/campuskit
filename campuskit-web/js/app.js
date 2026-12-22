/* CampusKit — Leihs-style Campus Inventory & Asset Management (single-page app)
 * Data lives in localStorage. No backend required.
 */
;(function () {
  'use strict'

  // ---------------------------------------------------------------------------
  // Utilities
  // ---------------------------------------------------------------------------
  const $ = (sel, root) => (root || document).querySelector(sel)
  const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel))
  const uid = (p) => (p || 'id') + '-' + Math.random().toString(36).slice(2, 9)
  const esc = (s) =>
    String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]))
  const pad = (n) => String(n).padStart(2, '0')
  const toISO = (d) => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate())
  const todayStr = () => toISO(new Date())
  const addDays = (n, from) => {
    const d = from ? new Date(from + 'T00:00:00') : new Date()
    d.setDate(d.getDate() + n)
    return toISO(d)
  }
  const fmtDate = (s) => {
    if (!s) return '—'
    const d = new Date(String(s).length <= 10 ? s + 'T00:00:00' : s)
    if (isNaN(d)) return s
    return d.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })
  }
  const fmtDateTime = (s) => {
    if (!s) return '—'
    const d = new Date(s)
    if (isNaN(d)) return s
    return d.toLocaleString('en-GB', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })
  }
  const money = (n) => (n === '' || n == null || isNaN(Number(n)) ? '—' : '₹' + Number(n).toLocaleString('en-IN'))
  const daysBetween = (a, b) => Math.round((new Date(b + 'T00:00:00') - new Date(a + 'T00:00:00')) / 86400000)

  // ---------------------------------------------------------------------------
  // State, storage, seed data
  // ---------------------------------------------------------------------------
  const STORAGE_KEY = 'campuskit_state_v1'

  function seedState() {
    const t = todayStr()
    const departments = [
      { id: 'dep-cse', name: 'Computer Science & Engineering', code: 'CSE', head: 'Dr. K. Srinivas' },
      { id: 'dep-ece', name: 'Electronics & Communication', code: 'ECE', head: 'Dr. M. Padmaja' },
      { id: 'dep-mec', name: 'Mechanical Engineering', code: 'MEC', head: 'Dr. R. Varma' },
      { id: 'dep-civ', name: 'Civil Engineering', code: 'CIV', head: 'Dr. S. Rao' },
      { id: 'dep-lab', name: 'Central Science Labs', code: 'LAB', head: 'Dr. A. Lakshmi' },
      { id: 'dep-lib', name: 'Central Library', code: 'LIB', head: 'Mr. P. Naidu' },
      { id: 'dep-adm', name: 'Administration', code: 'ADM', head: 'Mrs. G. Roja' }
    ]

    const A = (id, code, name, model, category, serial, departmentId, room, condition, purchaseDate, price, notes) => ({
      id, code, name, model, category, serial, departmentId, room, status: 'active', condition,
      purchaseDate, price, notes: notes || ''
    })

    const assets = [
      A('ast-001', 'CK-0001', 'Dell Latitude Laptop', 'Latitude 5440', 'Computers', 'DL5440-88213', 'dep-cse', 'CSE Lab-1', 'Good', '2024-06-12', 72000, 'Used for programming labs.'),
      A('ast-002', 'CK-0002', 'Dell Latitude Laptop', 'Latitude 5440', 'Computers', 'DL5440-88214', 'dep-cse', 'CSE Lab-1', 'Good', '2024-06-12', 72000, ''),
      A('ast-003', 'CK-0003', 'Dell OptiPlex Desktop', 'OptiPlex 7010', 'Computers', 'DO7010-11290', 'dep-cse', 'CSE Lab-2', 'Good', '2023-08-01', 54000, ''),
      A('ast-004', 'CK-0004', 'HP LaserJet Printer', 'LaserJet Pro M404', 'Printers', 'HP404-55120', 'dep-adm', 'Admin Office', 'Excellent', '2024-01-20', 28500, ''),
      A('ast-005', 'CK-0005', 'Epson Projector', 'EB-X49', 'Projectors', 'EPX49-33019', 'dep-cse', 'Seminar Hall A', 'Good', '2023-11-05', 46000, ''),
      A('ast-006', 'CK-0006', 'Epson Projector', 'EB-X49', 'Projectors', 'EPX49-33020', 'dep-ece', 'ECE Seminar Hall', 'Good', '2023-11-05', 46000, ''),
      A('ast-007', 'CK-0007', 'Digital Storage Oscilloscope', 'Tektronix TBS1052B', 'Lab Equipment', 'TK1052-7741', 'dep-ece', 'ECE Lab-1', 'Excellent', '2024-03-18', 68000, ''),
      A('ast-008', 'CK-0008', 'Function Generator', 'Rigol DG1022Z', 'Lab Equipment', 'RG1022-4410', 'dep-ece', 'ECE Lab-1', 'Good', '2024-03-18', 42000, ''),
      A('ast-009', 'CK-0009', 'Microscope (Binocular)', 'Olympus CX23', 'Lab Equipment', 'OLCX23-9087', 'dep-lab', 'Biology Lab', 'Excellent', '2023-07-22', 95000, ''),
      A('ast-010', 'CK-0010', 'Centrifuge Machine', 'Remi R-8C', 'Lab Equipment', 'RM8C-2201', 'dep-lab', 'Chemistry Lab', 'Good', '2023-07-22', 38000, ''),
      A('ast-011', 'CK-0011', 'Digital Multimeter', 'Fluke 117', 'Lab Equipment', 'FL117-6632', 'dep-ece', 'ECE Lab-2', 'Good', '2024-02-10', 18500, ''),
      A('ast-012', 'CK-0012', '3D Printer', 'Creality Ender-3 V3', 'Lab Equipment', 'CRV3-5508', 'dep-mec', 'Mechanical CAD Lab', 'Good', '2024-09-02', 32000, ''),
      A('ast-013', 'CK-0013', 'Lathe Machine', 'Kirloskar 4.5 ft', 'Machinery', 'KL45-0019', 'dep-mec', 'Workshop', 'Fair', '2021-05-14', 185000, 'Heavy equipment.'),
      A('ast-014', 'CK-0014', 'Welding Machine', 'ESAB Arc 400', 'Machinery', 'ES400-7745', 'dep-mec', 'Workshop', 'Good', '2022-01-11', 52000, ''),
      A('ast-015', 'CK-0015', 'Total Station', 'Leica FlexLine TS02', 'Survey Equipment', 'LTS02-3320', 'dep-civ', 'Survey Lab', 'Excellent', '2024-04-06', 245000, ''),
      A('ast-016', 'CK-0016', 'Concrete Mixer', 'Ajax Fiori 10/7', 'Machinery', 'AF107-8821', 'dep-civ', 'Civil Workshop', 'Fair', '2021-09-30', 210000, ''),
      A('ast-017', 'CK-0017', 'Study Table', 'Steel Frame 4ft', 'Furniture', 'ST-1101', 'dep-lib', 'Reading Hall', 'Good', '2022-06-15', 6500, ''),
      A('ast-018', 'CK-0018', 'Study Table', 'Steel Frame 4ft', 'Furniture', 'ST-1102', 'dep-lib', 'Reading Hall', 'Good', '2022-06-15', 6500, ''),
      A('ast-019', 'CK-0019', 'Office Chair', 'Mesh Back Ergonomic', 'Furniture', 'OC-2201', 'dep-adm', 'Admin Office', 'Good', '2023-02-20', 8200, ''),
      A('ast-020', 'CK-0020', 'Steel Almirah', 'Godrej 6 Shelf', 'Furniture', 'GA-3301', 'dep-adm', 'Records Room', 'Good', '2021-12-01', 14500, ''),
      A('ast-021', 'CK-0021', 'Wi-Fi Router', 'TP-Link Archer AX55', 'Networking', 'TPAX55-9901', 'dep-cse', 'Server Room', 'Good', '2024-07-19', 9800, ''),
      A('ast-022', 'CK-0022', 'Network Switch 24-Port', 'Cisco CBS250', 'Networking', 'CS250-4412', 'dep-cse', 'Server Room', 'Excellent', '2024-07-19', 32000, ''),
      A('ast-023', 'CK-0023', 'DSLR Camera', 'Canon EOS 1500D', 'Media Equipment', 'CN1500D-2205', 'dep-adm', 'Media Room', 'Good', '2023-10-10', 41000, 'Used for college events.'),
      A('ast-024', 'CK-0024', 'Portable Speaker', 'JBL PartyBox 110', 'Media Equipment', 'JBL110-7710', 'dep-adm', 'Media Room', 'Good', '2024-01-25', 26000, ''),
      A('ast-025', 'CK-0025', 'Water Cooler', 'Voltas 150L', 'Appliances', 'VT150-6650', 'dep-adm', 'Main Block Corridor', 'Fair', '2020-04-12', 28000, ''),
      A('ast-026', 'CK-0026', 'Old CRT Monitor', 'Samsung SyncMaster', 'Computers', 'SM-0091', 'dep-cse', 'Store Room', 'Poor', '2012-03-01', 5000, 'Retired — beyond repair.')
    ]
    assets[25].status = 'retired'

    const loans = [
      { id: 'loan-001', assetId: 'ast-005', borrower: 'Prof. R. Prasad', borrowerDept: 'CSE', borrowerEmail: 'prasad@college.edu', lentAt: addDays(-4), dueAt: addDays(3), returnedAt: null, notes: 'Workshop on AI' },
      { id: 'loan-002', assetId: 'ast-007', borrower: 'S. Harika', borrowerDept: 'ECE', borrowerEmail: 'harika@college.edu', lentAt: addDays(-9), dueAt: addDays(-2), returnedAt: null, notes: 'Final year project' },
      { id: 'loan-003', assetId: 'ast-001', borrower: 'M. Kiran', borrowerDept: 'CSE', borrowerEmail: 'kiran@college.edu', lentAt: addDays(-1), dueAt: addDays(6), returnedAt: null, notes: 'Hackathon team' },
      { id: 'loan-004', assetId: 'ast-023', borrower: 'Cultural Committee', borrowerDept: 'ADM', borrowerEmail: 'events@college.edu', lentAt: addDays(-15), dueAt: addDays(-8), returnedAt: addDays(-9), notes: 'Annual day photos' }
    ]

    const repairs = [
      { id: 'rep-001', assetId: 'ast-013', issue: 'Spindle making unusual noise and vibration.', reportedBy: 'Workshop Assistant', reportedAt: addDays(-3), status: 'in_progress', technician: 'Ravi Kumar', resolution: '', resolvedAt: null },
      { id: 'rep-002', assetId: 'ast-010', issue: 'Centrifuge does not reach set speed.', reportedBy: 'Dr. A. Lakshmi', reportedAt: addDays(-6), status: 'open', technician: '', resolution: '', resolvedAt: null },
      { id: 'rep-003', assetId: 'ast-004', issue: 'Paper jam error even with empty tray.', reportedBy: 'Admin Office', reportedAt: addDays(-12), status: 'resolved', technician: 'Ravi Kumar', resolution: 'Replaced pick-up roller and cleaned sensor.', resolvedAt: addDays(-10) }
    ]

    const supplies = [
      { id: 'sup-001', name: 'A4 Paper Ream (500 sheets)', category: 'Stationery', unit: 'ream', quantity: 18, minLevel: 10, location: 'Admin Store' },
      { id: 'sup-002', name: 'Printer Toner HP 88A', category: 'Printer Consumables', unit: 'cartridge', quantity: 3, minLevel: 5, location: 'Admin Store' },
      { id: 'sup-003', name: 'Whiteboard Marker (Blue)', category: 'Stationery', unit: 'box of 10', quantity: 22, minLevel: 8, location: 'CSE Lab-1' },
      { id: 'sup-004', name: 'Nitrilex Gloves (M)', category: 'Lab Consumables', unit: 'box of 100', quantity: 6, minLevel: 6, location: 'Chemistry Lab' },
      { id: 'sup-005', name: 'USB-C Charger 65W', category: 'IT Accessories', unit: 'piece', quantity: 9, minLevel: 4, location: 'CSE Lab-1' },
      { id: 'sup-006', name: 'HDMI Cable 2m', category: 'IT Accessories', unit: 'piece', quantity: 2, minLevel: 5, location: 'AV Store' },
      { id: 'sup-007', name: 'Chart Paper (White)', category: 'Stationery', unit: 'sheet', quantity: 120, minLevel: 40, location: 'Library Store' },
      { id: 'sup-008', name: 'Filter Paper Grade 1', category: 'Lab Consumables', unit: 'pack of 100', quantity: 14, minLevel: 5, location: 'Chemistry Lab' }
    ]

    const activity = [
      { id: uid('act'), at: new Date(Date.now() - 1000 * 60 * 30).toISOString(), text: 'Demo data loaded for CampusKit.' },
      { id: uid('act'), at: new Date(Date.now() - 1000 * 60 * 60 * 5).toISOString(), text: 'Laptop CK-0001 lent to M. Kiran (CSE).' },
      { id: uid('act'), at: new Date(Date.now() - 1000 * 60 * 60 * 26).toISOString(), text: 'Repair started on Lathe Machine CK-0013.' },
      { id: uid('act'), at: new Date(Date.now() - 1000 * 60 * 60 * 50).toISOString(), text: 'Projector CK-0005 lent to Prof. R. Prasad (CSE).' }
    ]

    return { assets, loans, repairs, supplies, departments, activity, meta: { version: 1 } }
  }

  let dbRef = null
  let lastLocalWriteAt = 0
  let hasLoadedRemote = false

  function toList(val) {
    if (Array.isArray(val)) return val.filter(Boolean)
    if (val && typeof val === 'object') return Object.values(val).filter(Boolean)
    return []
  }

  function normalizeState(parsed) {
    return {
      assets: toList(parsed.assets),
      loans: toList(parsed.loans),
      repairs: toList(parsed.repairs),
      supplies: toList(parsed.supplies),
      departments: toList(parsed.departments),
      activity: toList(parsed.activity),
      meta: parsed.meta && typeof parsed.meta === 'object' ? parsed.meta : { version: 1 }
    }
  }

  let state = load()

  function load() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY)
      if (raw) {
        const parsed = JSON.parse(raw)
        if (parsed && Array.isArray(parsed.assets)) {
          return normalizeState(parsed)
        }
      }
    } catch (e) {
      console.warn('Could not read saved data', e)
    }
    const s = seedState()
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(s)) } catch (e) { /* ignore */ }
    return s
  }

  function cacheLocal() {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(state)) } catch (e) { toast('Could not save data: ' + e.message, 'error') }
  }

  function save() {
    const ts = Date.now()
    state.meta = Object.assign({}, state.meta, { version: 1, updatedAt: ts })
    lastLocalWriteAt = ts
    cacheLocal()
    if (dbRef) {
      dbRef.set(state).catch((e) => {
        console.warn('Firebase sync failed:', e)
        toast('Cloud sync failed: ' + (e && e.message ? e.message : 'check database rules'), 'error')
      })
    }
  }

  function initFirebaseSync() {
    const cfg = window.CAMPUSKIT_FIREBASE_CONFIG
    if (!cfg || !cfg.databaseURL || !window.firebase || !firebase.database) return
    try {
      if (!firebase.apps.length) firebase.initializeApp(cfg)
      dbRef = firebase.database().ref('campuskit/state')
      dbRef.on('value', (snap) => {
        if (!snap.exists()) {
          save()
          hasLoadedRemote = true
          return
        }
        const raw = snap.val()
        if (!raw || !raw.assets) return
        const remote = normalizeState(raw)
        const remoteTs = remote.meta && remote.meta.updatedAt
        if (hasLoadedRemote && remoteTs && remoteTs === lastLocalWriteAt) return
        state = remote
        hasLoadedRemote = true
        cacheLocal()
        const modalRoot = $('#modal-root')
        if (!modalRoot || !modalRoot.innerHTML.trim()) render()
      }, (err) => {
        console.warn('Firebase Realtime Database read error:', err)
        toast('Could not connect to Firebase Database.', 'error')
      })
    } catch (e) {
      console.warn('Firebase init error:', e)
    }
  }

  function log(text) {
    state.activity.unshift({ id: uid('act'), at: new Date().toISOString(), text })
    state.activity = state.activity.slice(0, 120)
  }

  // ---------------------------------------------------------------------------
  // Derived helpers
  // ---------------------------------------------------------------------------
  const deptById = (id) => state.departments.find((d) => d.id === id)
  const deptName = (id) => (deptById(id) ? deptById(id).name : '—')
  const assetById = (id) => state.assets.find((a) => a.id === id)
  const activeLoanFor = (assetId) => state.loans.find((l) => l.assetId === assetId && !l.returnedAt)
  const openRepairsFor = (assetId) => state.repairs.filter((r) => r.assetId === assetId && r.status !== 'resolved')

  function assetState(asset) {
    if (asset.status === 'retired') return { key: 'retired', label: 'Retired' }
    const loan = activeLoanFor(asset.id)
    if (loan) {
      if (loan.dueAt < todayStr()) return { key: 'overdue', label: 'Overdue' }
      return { key: 'lent', label: 'On loan' }
    }
    if (openRepairsFor(asset.id).length) return { key: 'repair', label: 'In repair' }
    return { key: 'available', label: 'Available' }
  }

  const badge = (st) => '<span class="badge badge-' + st.key + '">' + esc(st.label) + '</span>'

  function qrUrlFor(asset) {
    return location.href.split('#')[0] + '#/asset/' + asset.id
  }

  // ---------------------------------------------------------------------------
  // Toasts & modals
  // ---------------------------------------------------------------------------
  function toast(msg, type) {
    const root = $('#toast-root')
    if (!root) return
    const el = document.createElement('div')
    el.className = 'toast ' + (type || '')
    el.textContent = msg
    root.appendChild(el)
    setTimeout(() => { el.style.opacity = '0'; el.style.transition = 'opacity .25s'; setTimeout(() => el.remove(), 260) }, 2600)
  }

  function openModal(opts) {
    const root = $('#modal-root')
    const wide = opts.wide ? ' modal-wide' : ''
    root.innerHTML =
      '<div class="modal-overlay" onclick="if(event.target===this)closeModal()">' +
        '<div class="modal' + wide + '" role="dialog" aria-modal="true">' +
          '<div class="modal-head"><h3>' + esc(opts.title) + '</h3><button class="modal-close" onclick="closeModal()" aria-label="Close">×</button></div>' +
          '<form id="modal-form" novalidate>' +
            '<div class="modal-body">' + opts.body + '</div>' +
            '<div class="modal-foot">' +
              '<button type="button" class="btn" onclick="closeModal()">Cancel</button>' +
              '<button type="submit" class="btn ' + (opts.danger ? 'btn-danger' : 'btn-primary') + '">' + esc(opts.submitLabel || 'Save') + '</button>' +
            '</div>' +
          '</form>' +
        '</div>' +
      '</div>'
    const form = $('#modal-form')
    form.addEventListener('submit', (ev) => {
      ev.preventDefault()
      opts.onSubmit(new FormData(form), form)
    })
    const first = form.querySelector('input,select,textarea')
    if (first) setTimeout(() => first.focus(), 30)
  }

  function closeModal() { $('#modal-root').innerHTML = '' }
  window.closeModal = closeModal

  const val = (fd, name) => String(fd.get(name) || '').trim()

  // ---------------------------------------------------------------------------
  // QR helpers
  // ---------------------------------------------------------------------------
  function qrSvg(text) {
    if (typeof window.qrcode !== 'function') return '<div class="muted small">QR library not loaded</div>'
    const lib = window.qrcode
    if (lib.stringToBytesFuncs && lib.stringToBytesFuncs['UTF-8']) lib.stringToBytes = lib.stringToBytesFuncs['UTF-8']
    const qr = lib(0, 'M')
    qr.addData(String(text))
    qr.make()
    return qr.createSvgTag({ cellSize: 4, margin: 2, scalable: true, alt: { text: 'QR code' } })
  }

  function qrBox(text, px) {
    return '<div class="qr-box" style="width:' + px + 'px;height:' + px + 'px">' + qrSvg(text) + '</div>'
  }

  function qrPngDataUrl(text, scale) {
    const lib = window.qrcode
    if (lib.stringToBytesFuncs && lib.stringToBytesFuncs['UTF-8']) lib.stringToBytes = lib.stringToBytesFuncs['UTF-8']
    const qr = lib(0, 'M')
    qr.addData(String(text))
    qr.make()
    const count = qr.getModuleCount(), margin = 4, cell = scale || 8
    const size = (count + margin * 2) * cell
    const canvas = document.createElement('canvas')
    canvas.width = size; canvas.height = size
    const ctx = canvas.getContext('2d')
    ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, size, size)
    ctx.fillStyle = '#000000'
    for (let r = 0; r < count; r++) for (let c = 0; c < count; c++) {
      if (qr.isDark(r, c)) ctx.fillRect((c + margin) * cell, (r + margin) * cell, cell, cell)
    }
    return canvas.toDataURL('image/png')
  }

  function downloadDataUrl(filename, dataUrl) {
    const a = document.createElement('a')
    a.href = dataUrl
    a.download = filename
    document.body.appendChild(a)
    a.click()
    a.remove()
  }

  function printHtml(html) {
    const iframe = document.createElement('iframe')
    iframe.style.position = 'fixed'; iframe.style.right = '0'; iframe.style.bottom = '0'
    iframe.style.width = '0'; iframe.style.height = '0'; iframe.style.border = '0'
    document.body.appendChild(iframe)
    const doc = iframe.contentWindow.document
    doc.open(); doc.write(html); doc.close()
    setTimeout(() => {
      try { iframe.contentWindow.focus(); iframe.contentWindow.print() } catch (e) { console.error(e) }
      setTimeout(() => iframe.remove(), 4000)
    }, 150)
  }

  function printLabels(assetList) {
    const list = (assetList || []).filter(Boolean)
    if (!list.length) { toast('No assets to print.', 'error'); return }
    const labels = list.map((a) => {
      const url = qrUrlFor(a)
      return (
        '<div class="lbl">' +
          '<div class="lbl-code">' + esc(a.code) + '</div>' +
          '<div class="lbl-qr">' + qrSvg(url) + '</div>' +
          '<div class="lbl-name">' + esc(a.name) + '</div>' +
          '<div class="lbl-hint">Scan to open this asset in CampusKit</div>' +
        '</div>'
      )
    }).join('')
    const html =
      '<!doctype html><html><head><meta charset="utf-8"><title>CampusKit asset QR labels</title><style>' +
      '@page{margin:10mm}' +
      'body{font-family:Segoe UI,Arial,sans-serif;margin:0;padding:10px;background:#fff;color:#0f172a}' +
      '.lbl{display:inline-block;vertical-align:top;width:56mm;margin:0 4mm 4mm 0;padding:3mm;border:1px solid #cbd5e1;' +
      'border-radius:2mm;text-align:center;page-break-inside:avoid;box-sizing:border-box}' +
      '.lbl-code{font-weight:800;font-size:11pt;font-family:Consolas,monospace;margin-bottom:1.5mm}' +
      '.lbl-qr svg{width:40mm;height:40mm;display:block;margin:0 auto}' +
      '.lbl-name{font-size:8pt;margin-top:1.5mm;font-weight:600}' +
      '.lbl-hint{font-size:6.5pt;color:#64748b;margin-top:1mm}' +
      '</style></head><body>' + labels +
      '<script>window.onload=function(){window.focus();window.print();}<' + '/script></body></html>'
    printHtml(html)
  }

  // ---------------------------------------------------------------------------
  // Router
  // ---------------------------------------------------------------------------
  const ui = {
    inventory: { q: '', dept: 'all', status: 'all', category: 'all' },
    lending: { tab: 'active' },
    repairs: { tab: 'open' },
    qrAssetId: null,
    scan: { stream: null, timer: null, active: false }
  }

  function parseRoute() {
    const h = (location.hash || '#/dashboard').replace(/^#\/?/, '')
    const parts = h.split('/').filter(Boolean)
    return { name: parts[0] || 'dashboard', param: parts[1] || '' }
  }

  const TITLES = {
    dashboard: 'Dashboard', inventory: 'Inventory', asset: 'Asset details', lending: 'Lending',
    repairs: 'Repairs', qr: 'QR Center', supplies: 'Supplies', departments: 'Departments', reports: 'Reports'
  }

  function render() {
    stopScan()
    try { window.getSelection().removeAllRanges() } catch (e) { /* ignore */ }
    const route = parseRoute()
    $$('#nav a').forEach((a) => a.classList.toggle('active', a.dataset.route === route.name || (route.name === 'asset' && a.dataset.route === 'inventory')))
    $('#topbar-title').textContent = TITLES[route.name] || 'CampusKit'
    $('#today-pill').textContent = new Date().toLocaleDateString('en-GB', { weekday: 'short', day: '2-digit', month: 'short', year: 'numeric' })
    const app = $('#app')
    let html = ''
    switch (route.name) {
      case 'inventory': html = viewInventory(); break
      case 'asset': html = viewAsset(route.param); break
      case 'lending': html = viewLending(); break
      case 'repairs': html = viewRepairs(); break
      case 'qr': html = viewQr(); break
      case 'supplies': html = viewSupplies(); break
      case 'departments': html = viewDepartments(); break
      case 'reports': html = viewReports(); break
      default: html = viewDashboard()
    }
    app.innerHTML = html
    $('#sidebar').classList.remove('open')
    window.scrollTo(0, 0)
    afterRender(route)
  }

  function afterRender(route) {
    if (route.name === 'inventory') {
      const q = $('#inv-q'); if (q) q.addEventListener('input', (e) => { ui.inventory.q = e.target.value; refreshInventoryTable() })
    }
    if (route.name === 'qr') updateLabelCount()
  }

  // ---------------------------------------------------------------------------
  // View: Dashboard
  // ---------------------------------------------------------------------------
  function viewDashboard() {
    const states = state.assets.map((a) => ({ a, st: assetState(a) }))
    const count = (k) => states.filter((x) => x.st.key === k).length
    const activeLoans = state.loans.filter((l) => !l.returnedAt)
    const overdue = activeLoans.filter((l) => l.dueAt < todayStr())
    const openReps = state.repairs.filter((r) => r.status !== 'resolved')
    const lowSupplies = state.supplies.filter((s) => s.quantity <= s.minLevel)
    const totalValue = state.assets.filter((a) => a.status !== 'retired').reduce((s, a) => s + (Number(a.price) || 0), 0)

    const stat = (tone, ico, num, label) =>
      '<div class="stat"><div class="stat-ico tone-' + tone + '">' + ico + '</div><div><div class="stat-num">' + num + '</div><div class="stat-label">' + esc(label) + '</div></div></div>'

    const overdueRows = overdue.length
      ? overdue.map((l) => {
          const a = assetById(l.assetId) || {}
          return '<tr><td><span class="cell-main">' + esc(a.code || '—') + '</span><div class="cell-sub">' + esc(a.name || 'Deleted asset') + '</div></td>' +
            '<td>' + esc(l.borrower) + '<div class="cell-sub">' + esc(l.borrowerDept) + '</div></td>' +
            '<td>' + fmtDate(l.dueAt) + '</td>' +
            '<td><span class="badge badge-overdue">' + daysBetween(l.dueAt, todayStr()) + ' day(s) late</span></td>' +
            '<td><button class="btn btn-xs" onclick="returnLoan(\'' + l.id + '\')">Return</button></td></tr>'
        }).join('')
      : '<tr><td colspan="5" class="empty">No overdue loans. Great job!</td></tr>'

    const deptRows = state.departments.map((d) => {
      const list = states.filter((x) => x.a.departmentId === d.id)
      const avail = list.filter((x) => x.st.key === 'available').length
      return '<li><span><strong>' + esc(d.code) + '</strong> · ' + esc(d.name) + '</span><span class="muted">' + avail + ' / ' + list.length + ' available</span></li>'
    }).join('')

    const activity = state.activity.slice(0, 8).map((e) =>
      '<li><span class="activity-dot"></span><div><div>' + esc(e.text) + '</div><div class="cell-sub">' + fmtDateTime(e.at) + '</div></div></li>'
    ).join('') || '<li class="muted">No activity yet.</li>'

    return (
      '<div class="page-head"><div><h1>Dashboard</h1><p>One source of truth for campus assets, loans, repairs and stock.</p></div>' +
      '<div class="spacer"></div><button class="btn" onclick="location.hash=\'#/qr\'">▩ QR Center</button></div>' +
      '<div class="grid stats-grid mb-16">' +
        stat('teal', '▤', state.assets.length, 'Total assets') +
        stat('green', '✓', count('available'), 'Available') +
        stat('blue', '⇄', activeLoans.length, 'On loan') +
        stat('red', '!', overdue.length, 'Overdue') +
        stat('amber', '⚒', openReps.length, 'In repair') +
        stat('gray', '₹', '₹' + Math.round(totalValue / 1000) + 'k', 'Active asset value') +
      '</div>' +
      '<div class="two-col mb-16">' +
        '<div class="panel"><div class="panel-head"><h2>Overdue loans</h2><div class="spacer"></div><a href="#/lending">All loans →</a></div>' +
          '<div class="table-wrap"><table class="tbl"><thead><tr><th>Asset</th><th>Borrower</th><th>Due</th><th>Status</th><th></th></tr></thead><tbody>' + overdueRows + '</tbody></table></div></div>' +
        '<div class="panel"><div class="panel-head"><h2>Open repairs</h2><div class="spacer"></div><a href="#/repairs">All repairs →</a></div>' +
          '<div class="panel-body">' + (openReps.length ? '<ul class="kv-list">' + openReps.map((r) => {
            const a = assetById(r.assetId) || {}
            return '<li><span><strong>' + esc(a.code || '—') + '</strong> ' + esc(a.name || '') + '<div class="cell-sub">' + esc(r.issue) + '</div></span>' +
              '<span class="badge badge-' + r.status + '">' + (r.status === 'open' ? 'Open' : 'In progress') + '</span></li>'
          }).join('') + '</ul>' : '<div class="empty">No open repairs.</div>') + '</div></div>' +
      '</div>' +
      '<div class="two-col-even">' +
        '<div class="panel"><div class="panel-head"><h2>Department availability</h2><div class="spacer"></div><a href="#/departments">Manage →</a></div><div class="panel-body"><ul class="kv-list">' + deptRows + '</ul></div></div>' +
        '<div class="panel"><div class="panel-head"><h2>Low stock alerts</h2><div class="spacer"></div><a href="#/supplies">Supplies →</a></div><div class="panel-body">' +
          (lowSupplies.length ? '<ul class="kv-list">' + lowSupplies.map((s) => '<li><span><strong>' + esc(s.name) + '</strong><div class="cell-sub">' + esc(s.location) + '</div></span><span class="badge badge-low">' + s.quantity + ' ' + esc(s.unit) + ' left</span></li>').join('') + '</ul>' : '<div class="empty">All stock levels are healthy.</div>') +
        '</div></div>' +
      '</div>' +
      '<div class="panel mt-16"><div class="panel-head"><h2>Recent activity</h2></div><div class="panel-body"><ul class="activity-list">' + activity + '</ul></div></div>'
    )
  }

  // ---------------------------------------------------------------------------
  // View: Inventory
  // ---------------------------------------------------------------------------
  function filteredAssets() {
    const f = ui.inventory
    const q = f.q.trim().toLowerCase()
    return state.assets.filter((a) => {
      if (f.dept !== 'all' && a.departmentId !== f.dept) return false
      if (f.category !== 'all' && a.category !== f.category) return false
      if (f.status !== 'all' && assetState(a).key !== f.status) return false
      if (q) {
        const hay = [a.code, a.name, a.model, a.serial, a.category, a.room, deptName(a.departmentId)].join(' ').toLowerCase()
        if (!hay.includes(q)) return false
      }
      return true
    })
  }

  function viewInventory() {
    const cats = Array.from(new Set(state.assets.map((a) => a.category))).sort()
    return (
      '<div class="page-head"><div><h1>Inventory</h1><p>' + state.assets.length + ' assets across ' + state.departments.length + ' departments.</p></div>' +
      '<div class="spacer"></div>' +
      '<button class="btn" onclick="exportInventoryCsv()">Export CSV</button>' +
      '<button class="btn btn-primary" onclick="openAssetModal()">+ Add asset</button></div>' +
      '<div class="panel"><div class="panel-body">' +
        '<div class="toolbar">' +
          '<input type="search" id="inv-q" placeholder="Search code, name, serial, room…" value="' + esc(ui.inventory.q) + '" style="min-width:240px">' +
          '<select onchange="ui.inventory.dept=this.value;refreshInventoryTable()">' +
            '<option value="all">All departments</option>' +
            state.departments.map((d) => '<option value="' + d.id + '"' + (ui.inventory.dept === d.id ? ' selected' : '') + '>' + esc(d.code) + ' — ' + esc(d.name) + '</option>').join('') +
          '</select>' +
          '<select onchange="ui.inventory.category=this.value;refreshInventoryTable()">' +
            '<option value="all">All categories</option>' + cats.map((c) => '<option value="' + esc(c) + '"' + (ui.inventory.category === c ? ' selected' : '') + '>' + esc(c) + '</option>').join('') +
          '</select>' +
          '<select onchange="ui.inventory.status=this.value;refreshInventoryTable()">' +
            ['all', 'available', 'lent', 'overdue', 'repair', 'retired'].map((s) => '<option value="' + s + '"' + (ui.inventory.status === s ? ' selected' : '') + '>' + (s === 'all' ? 'All statuses' : s[0].toUpperCase() + s.slice(1)) + '</option>').join('') +
          '</select>' +
          '<div class="spacer"></div><span class="muted small" id="inv-count"></span>' +
        '</div>' +
        '<div class="table-wrap" id="inv-table-wrap">' + inventoryTableHtml() + '</div>' +
      '</div></div>'
    )
  }

  function inventoryTableHtml() {
    const list = filteredAssets()
    if (!list.length) return '<div class="empty">No assets match your filters.</div>'
    const rows = list.map((a) => {
      const st = assetState(a)
      return '<tr>' +
        '<td><span class="cell-main mono">' + esc(a.code) + '</span></td>' +
        '<td><a href="#/asset/' + a.id + '" class="cell-main">' + esc(a.name) + '</a><div class="cell-sub">' + esc(a.model) + ' · ' + esc(a.category) + '</div></td>' +
        '<td class="col-cat">' + esc(a.category) + '</td>' +
        '<td>' + esc(deptById(a.departmentId) ? deptById(a.departmentId).code : '—') + '<div class="cell-sub">' + esc(a.room) + '</div></td>' +
        '<td>' + badge(st) + '</td>' +
        '<td><div class="actions">' +
          '<button class="btn btn-xs" onclick="location.hash=\'#/asset/' + a.id + '\'">View</button>' +
          '<button class="btn btn-xs" onclick="openQrModal(\'' + a.id + '\')">QR</button>' +
          (st.key === 'available' ? '<button class="btn btn-xs btn-blue" onclick="openLendModal(\'' + a.id + '\')">Lend</button>' : '') +
          (st.key === 'lent' || st.key === 'overdue' ? '<button class="btn btn-xs" onclick="returnLoan(\'' + activeLoanFor(a.id).id + '\')">Return</button>' : '') +
        '</div></td>' +
      '</tr>'
    }).join('')
    return '<table class="tbl"><thead><tr><th>Code</th><th>Asset</th><th class="col-cat">Category</th><th>Department</th><th>Status</th><th>Actions</th></tr></thead><tbody>' + rows + '</tbody></table>'
  }

  function refreshInventoryTable() {
    const wrap = $('#inv-table-wrap')
    if (wrap) wrap.innerHTML = inventoryTableHtml()
    const c = $('#inv-count')
    if (c) c.textContent = filteredAssets().length + ' shown'
  }
  window.refreshInventoryTable = refreshInventoryTable

  // ---------------------------------------------------------------------------
  // View: Asset detail
  // ---------------------------------------------------------------------------
  function viewAsset(id) {
    const a = assetById(id)
    if (!a) return '<div class="panel"><div class="panel-body"><h2>Asset not found</h2><p class="muted">It may have been deleted.</p><a class="btn" href="#/inventory">← Back to inventory</a></div></div>'
    const st = assetState(a)
    const loan = activeLoanFor(a.id)
    const repairs = state.repairs.filter((r) => r.assetId === a.id).sort((x, y) => (y.reportedAt || '').localeCompare(x.reportedAt || ''))
    const loans = state.loans.filter((l) => l.assetId === a.id).sort((x, y) => (y.lentAt || '').localeCompare(x.lentAt || ''))
    const url = qrUrlFor(a)

    const actions = []
    if (st.key === 'available') actions.push('<button class="btn btn-blue" onclick="openLendModal(\'' + a.id + '\')">⇄ Lend asset</button>')
    if (loan) actions.push('<button class="btn" onclick="returnLoan(\'' + loan.id + '\')">Return asset</button>')
    if (st.key !== 'retired' && !loan) actions.push('<button class="btn" onclick="openRepairModal(\'' + a.id + '\')">⚒ Report issue</button>')
    actions.push('<button class="btn" onclick="openAssetModal(\'' + a.id + '\')">Edit</button>')
    actions.push('<button class="btn btn-danger" onclick="deleteAsset(\'' + a.id + '\')">Delete</button>')

    const infoRow = (k, v) => '<div class="info-row"><div class="k">' + esc(k) + '</div><div class="v">' + v + '</div></div>'

    const loanRows = loans.length ? loans.map((l) =>
      '<tr><td>' + esc(l.borrower) + '<div class="cell-sub">' + esc(l.borrowerDept) + '</div></td>' +
      '<td>' + fmtDate(l.lentAt) + '</td><td>' + fmtDate(l.dueAt) + '</td>' +
      '<td>' + (l.returnedAt ? '<span class="badge badge-available">Returned ' + fmtDate(l.returnedAt) + '</span>' : (l.dueAt < todayStr() ? '<span class="badge badge-overdue">Overdue</span>' : '<span class="badge badge-lent">On loan</span>')) + '</td>' +
      '<td>' + (l.returnedAt ? '—' : '<button class="btn btn-xs" onclick="returnLoan(\'' + l.id + '\')">Return</button>') + '</td></tr>'
    ).join('') : '<tr><td colspan="5" class="empty">Never lent.</td></tr>'

    const repairRows = repairs.length ? repairs.map((r) =>
      '<tr><td><div>' + esc(r.issue) + '</div>' + (r.resolution ? '<div class="cell-sub">Fix: ' + esc(r.resolution) + '</div>' : '') + '</td>' +
      '<td>' + fmtDate(r.reportedAt) + '</td><td>' + esc(r.technician || '—') + '</td>' +
      '<td><span class="badge badge-' + r.status + '">' + r.status.replace('_', ' ') + '</span></td></tr>'
    ).join('') : '<tr><td colspan="4" class="empty">No repair history.</td></tr>'

    return (
      '<a class="back-link" href="#/inventory">← Back to inventory</a>' +
      '<div class="detail-head">' +
        '<div><h1>' + esc(a.name) + '</h1><div class="sub"><span class="mono">' + esc(a.code) + '</span> · ' + esc(a.model) + ' · ' + esc(a.category) + '</div></div>' +
        '<div style="padding-top:6px">' + badge(st) + '</div>' +
        '<div class="detail-actions">' + actions.join('') + '</div>' +
      '</div>' +
      (loan ? '<div class="panel mb-16" style="border-color:#bfdbfe;background:#eff6ff"><div class="panel-body"><strong>Currently with ' + esc(loan.borrower) + '</strong> (' + esc(loan.borrowerDept) + ') — due ' + fmtDate(loan.dueAt) +
        (loan.dueAt < todayStr() ? ' <span class="badge badge-overdue">Overdue by ' + daysBetween(loan.dueAt, todayStr()) + ' day(s)</span>' : '') + (loan.notes ? '<div class="cell-sub">' + esc(loan.notes) + '</div>' : '') + '</div></div>' : '') +
      '<div class="two-col mb-16">' +
        '<div class="panel"><div class="panel-head"><h2>Asset information</h2></div><div class="panel-body"><div class="info-grid">' +
          infoRow('Inventory code', '<span class="mono">' + esc(a.code) + '</span>') +
          infoRow('Serial number', esc(a.serial || '—')) +
          infoRow('Category', esc(a.category)) +
          infoRow('Condition', esc(a.condition || '—')) +
          infoRow('Department', esc(deptName(a.departmentId))) +
          infoRow('Location / Room', esc(a.room || '—')) +
          infoRow('Purchase date', fmtDate(a.purchaseDate)) +
          infoRow('Purchase price', money(a.price)) +
          infoRow('Record status', a.status === 'retired' ? 'Retired' : 'Active') +
          infoRow('Notes', esc(a.notes || '—')) +
        '</div></div></div>' +
        '<div class="panel"><div class="panel-head"><h2>Asset QR code</h2></div><div class="panel-body">' +
          '<div class="qr-card">' + qrBox(url, 170) +
            '<div class="qr-meta"><div class="qr-title">Scan to open this asset</div><div class="qr-code">' + esc(a.code) + '</div>' +
            '<div class="qr-url">' + esc(url) + '</div>' +
            '<div class="qr-actions">' +
              '<button class="btn btn-sm btn-primary" onclick="printLabels([\'' + a.id + '\'])">Print QR label</button>' +
              '<button class="btn btn-sm" onclick="downloadAssetQr(\'' + a.id + '\')">Download PNG</button>' +
              '<button class="btn btn-sm" onclick="copyAssetLink(\'' + a.id + '\')">Copy link</button>' +
            '</div></div>' +
          '</div>' +
        '</div></div>' +
      '</div>' +
      '<div class="panel mb-16"><div class="panel-head"><h2>Loan history</h2></div><div class="table-wrap"><table class="tbl"><thead><tr><th>Borrower</th><th>Lent</th><th>Due</th><th>Status</th><th></th></tr></thead><tbody>' + loanRows + '</tbody></table></div></div>' +
      '<div class="panel"><div class="panel-head"><h2>Repair history</h2></div><div class="table-wrap"><table class="tbl"><thead><tr><th>Issue</th><th>Reported</th><th>Technician</th><th>Status</th></tr></thead><tbody>' + repairRows + '</tbody></table></div></div>'
    )
  }

  // ---------------------------------------------------------------------------
  // View: Lending
  // ---------------------------------------------------------------------------
  function viewLending() {
    const active = state.loans.filter((l) => !l.returnedAt).sort((a, b) => a.dueAt.localeCompare(b.dueAt))
    const history = state.loans.filter((l) => l.returnedAt).sort((a, b) => (b.returnedAt || '').localeCompare(a.returnedAt || ''))
    const tab = ui.lending.tab

    const activeRows = active.length ? active.map((l) => {
      const a = assetById(l.assetId) || {}
      const late = l.dueAt < todayStr()
      return '<tr>' +
        '<td><span class="cell-main mono">' + esc(a.code || '—') + '</span><div class="cell-sub">' + esc(a.name || 'Deleted asset') + '</div></td>' +
        '<td>' + esc(l.borrower) + '<div class="cell-sub">' + esc(l.borrowerDept) + (l.borrowerEmail ? ' · ' + esc(l.borrowerEmail) : '') + '</div></td>' +
        '<td>' + fmtDate(l.lentAt) + '</td>' +
        '<td>' + fmtDate(l.dueAt) + (late ? '<div><span class="badge badge-overdue">' + daysBetween(l.dueAt, todayStr()) + ' day(s) late</span></div>' : '') + '</td>' +
        '<td>' + (late ? '<span class="badge badge-overdue">Overdue</span>' : '<span class="badge badge-lent">On loan</span>') + '</td>' +
        '<td><button class="btn btn-sm" onclick="returnLoan(\'' + l.id + '\')">Return</button></td></tr>'
    }).join('') : '<tr><td colspan="6" class="empty">No active loans.</td></tr>'

    const histRows = history.length ? history.map((l) => {
      const a = assetById(l.assetId) || {}
      return '<tr><td><span class="cell-main mono">' + esc(a.code || '—') + '</span><div class="cell-sub">' + esc(a.name || 'Deleted asset') + '</div></td>' +
        '<td>' + esc(l.borrower) + '<div class="cell-sub">' + esc(l.borrowerDept) + '</div></td>' +
        '<td>' + fmtDate(l.lentAt) + '</td><td>' + fmtDate(l.dueAt) + '</td><td>' + fmtDate(l.returnedAt) + '</td></tr>'
    }).join('') : '<tr><td colspan="5" class="empty">No returned loans yet.</td></tr>'

    return (
      '<div class="page-head"><div><h1>Lending</h1><p>Hand over assets, track due dates and take returns.</p></div>' +
      '<div class="spacer"></div><button class="btn btn-primary" onclick="openLendModal()">+ New loan</button></div>' +
      '<div class="panel"><div class="panel-head">' +
        '<button class="btn btn-sm ' + (tab === 'active' ? 'btn-primary' : '') + '" onclick="ui.lending.tab=\'active\';render()">Active loans (' + active.length + ')</button>' +
        '<button class="btn btn-sm ' + (tab === 'history' ? 'btn-primary' : '') + '" onclick="ui.lending.tab=\'history\';render()">History (' + history.length + ')</button>' +
      '</div><div class="table-wrap">' +
        (tab === 'active'
          ? '<table class="tbl"><thead><tr><th>Asset</th><th>Borrower</th><th>Lent</th><th>Due</th><th>Status</th><th></th></tr></thead><tbody>' + activeRows + '</tbody></table>'
          : '<table class="tbl"><thead><tr><th>Asset</th><th>Borrower</th><th>Lent</th><th>Due</th><th>Returned</th></tr></thead><tbody>' + histRows + '</tbody></table>') +
      '</div></div>'
    )
  }

  // ---------------------------------------------------------------------------
  // View: Repairs
  // ---------------------------------------------------------------------------
  function viewRepairs() {
    const open = state.repairs.filter((r) => r.status !== 'resolved').sort((a, b) => (a.reportedAt || '').localeCompare(b.reportedAt || ''))
    const done = state.repairs.filter((r) => r.status === 'resolved').sort((a, b) => (b.resolvedAt || '').localeCompare(a.resolvedAt || ''))
    const tab = ui.repairs.tab

    const openRows = open.length ? open.map((r) => {
      const a = assetById(r.assetId) || {}
      return '<tr>' +
        '<td><span class="cell-main mono">' + esc(a.code || '—') + '</span><div class="cell-sub">' + esc(a.name || 'Deleted asset') + '</div></td>' +
        '<td>' + esc(r.issue) + '</td>' +
        '<td>' + esc(r.reportedBy || '—') + '<div class="cell-sub">' + fmtDate(r.reportedAt) + '</div></td>' +
        '<td>' + esc(r.technician || '—') + '</td>' +
        '<td><span class="badge badge-' + r.status + '">' + (r.status === 'open' ? 'Open' : 'In progress') + '</span></td>' +
        '<td><div class="actions">' +
          (r.status === 'open' ? '<button class="btn btn-xs btn-blue" onclick="startRepair(\'' + r.id + '\')">Start</button>' : '') +
          '<button class="btn btn-xs btn-primary" onclick="openResolveRepair(\'' + r.id + '\')">Resolve</button>' +
        '</div></td></tr>'
    }).join('') : '<tr><td colspan="6" class="empty">No open repairs.</td></tr>'

    const doneRows = done.length ? done.map((r) => {
      const a = assetById(r.assetId) || {}
      return '<tr><td><span class="cell-main mono">' + esc(a.code || '—') + '</span><div class="cell-sub">' + esc(a.name || 'Deleted asset') + '</div></td>' +
        '<td>' + esc(r.issue) + '<div class="cell-sub">Fix: ' + esc(r.resolution || '—') + '</div></td>' +
        '<td>' + esc(r.technician || '—') + '</td><td>' + fmtDate(r.resolvedAt) + '</td></tr>'
    }).join('') : '<tr><td colspan="4" class="empty">No resolved repairs yet.</td></tr>'

    return (
      '<div class="page-head"><div><h1>Repairs</h1><p>Report faults and track them until the asset is back in service.</p></div>' +
      '<div class="spacer"></div><button class="btn btn-primary" onclick="openRepairModal()">+ Report issue</button></div>' +
      '<div class="panel"><div class="panel-head">' +
        '<button class="btn btn-sm ' + (tab === 'open' ? 'btn-primary' : '') + '" onclick="ui.repairs.tab=\'open\';render()">Open (' + open.length + ')</button>' +
        '<button class="btn btn-sm ' + (tab === 'done' ? 'btn-primary' : '') + '" onclick="ui.repairs.tab=\'done\';render()">Resolved (' + done.length + ')</button>' +
      '</div><div class="table-wrap">' +
        (tab === 'done'
          ? '<table class="tbl"><thead><tr><th>Asset</th><th>Issue / Fix</th><th>Technician</th><th>Resolved</th></tr></thead><tbody>' + doneRows + '</tbody></table>'
          : '<table class="tbl"><thead><tr><th>Asset</th><th>Issue</th><th>Reported</th><th>Technician</th><th>Status</th><th>Actions</th></tr></thead><tbody>' + openRows + '</tbody></table>') +
      '</div></div>'
    )
  }

  // ---------------------------------------------------------------------------
  // View: QR Center
  // ---------------------------------------------------------------------------
  function viewQr() {
    const assets = state.assets.filter((a) => a.status !== 'retired')
    if (!ui.qrAssetId || !assets.some((a) => a.id === ui.qrAssetId)) ui.qrAssetId = assets.length ? assets[0].id : null
    const sel = assets.find((a) => a.id === ui.qrAssetId)
    const url = sel ? qrUrlFor(sel) : ''

    return (
      '<div class="page-head"><div><h1>QR Center</h1><p>Generate QR labels for assets and scan a code to jump straight to the asset.</p></div></div>' +
      '<div class="two-col-even mb-16">' +
        '<div class="panel"><div class="panel-head"><h2>Generate asset QR</h2></div><div class="panel-body">' +
          '<div class="field"><label>Asset</label><select onchange="ui.qrAssetId=this.value;render()">' +
            assets.map((a) => '<option value="' + a.id + '"' + (a.id === ui.qrAssetId ? ' selected' : '') + '>' + esc(a.code) + ' — ' + esc(a.name) + ' (' + esc(a.room) + ')</option>').join('') +
          '</select></div>' +
          (sel ? '<div class="qr-preview-wrap">' + qrBox(url, 240) +
            '<div class="center"><div class="mono" style="font-weight:700;font-size:16px">' + esc(sel.code) + '</div><div class="muted small">' + esc(sel.name) + '</div><div class="muted small" style="word-break:break-all;max-width:320px">' + esc(url) + '</div></div>' +
            '<div class="qr-actions center">' +
              '<button class="btn btn-primary btn-sm" onclick="printLabels([\'' + sel.id + '\'])">Print QR label</button>' +
              '<button class="btn btn-sm" onclick="downloadAssetQr(\'' + sel.id + '\')">Download PNG</button>' +
              '<button class="btn btn-sm" onclick="copyAssetLink(\'' + sel.id + '\')">Copy link</button>' +
              '<button class="btn btn-sm" onclick="location.hash=\'#/asset/' + sel.id + '\'">Open asset</button>' +
            '</div></div>' : '<div class="empty">No assets available.</div>') +
        '</div></div>' +

        '<div class="panel"><div class="panel-head"><h2>Scan a QR code</h2></div><div class="panel-body">' +
          '<div class="scan-video-wrap" id="scan-wrap"><video id="scan-video" playsinline muted></video><div id="scan-placeholder" class="small">Camera preview appears here</div></div>' +
          '<div class="qr-actions mt-16">' +
            '<button class="btn btn-primary btn-sm" id="scan-start" onclick="startScan()">▶ Start camera scan</button>' +
            '<button class="btn btn-sm" id="scan-stop" onclick="stopScan()" style="display:none">■ Stop camera</button>' +
            '<label class="btn btn-sm" style="margin:0">Scan from image<input type="file" accept="image/*" onchange="scanImageFile(this)" style="display:none"></label>' +
          '</div>' +
          '<div class="field mt-16"><label>Or enter asset code / paste scanned link</label>' +
            '<div style="display:flex;gap:8px"><input type="text" id="scan-manual" placeholder="e.g. CK-0005" onkeydown="if(event.key===\'Enter\'){handleScannedText(this.value);this.value=\'\'}">' +
            '<button class="btn btn-sm" onclick="handleScannedText(document.getElementById(\'scan-manual\').value)">Open</button></div>' +
          '</div>' +
          '<div class="scan-hint">Camera scanning uses the browser BarcodeDetector API (Chrome / Edge). If your browser does not support it, enter the code manually or scan the printed QR with your phone camera — it opens the asset link directly.</div>' +
        '</div></div>' +
      '</div>' +

      '<div class="panel"><div class="panel-head"><h2>Print a sheet of QR labels</h2></div><div class="panel-body">' +
        '<div class="toolbar" style="margin-bottom:10px">' +
          '<select id="label-dept" onchange="updateLabelCount()"><option value="all">All departments</option>' +
            state.departments.map((d) => '<option value="' + d.id + '">' + esc(d.code) + ' — ' + esc(d.name) + '</option>').join('') +
          '</select>' +
          '<label class="check"><input type="checkbox" id="label-available" checked onchange="updateLabelCount()"> Only available assets</label>' +
          '<span class="muted small" id="label-count"></span>' +
          '<div class="spacer"></div>' +
          '<button class="btn btn-primary" onclick="printLabelSheet()">Print labels</button>' +
        '</div>' +
        '<div class="muted small">Each label contains the inventory code, the asset name and a QR code that opens that asset when scanned.</div>' +
      '</div></div>'
    )
  }

  function labelSheetAssets() {
    const dept = $('#label-dept') ? $('#label-dept').value : 'all'
    const onlyAvail = $('#label-available') ? $('#label-available').checked : false
    return state.assets.filter((a) => a.status !== 'retired' && (dept === 'all' || a.departmentId === dept) && (!onlyAvail || assetState(a).key === 'available'))
  }

  function updateLabelCount() {
    const c = $('#label-count')
    if (c) c.textContent = labelSheetAssets().length + ' label(s) will be printed'
  }

  function printLabelSheet() {
    printLabels(labelSheetAssets())
  }

  // ---------------------------------------------------------------------------
  // View: Supplies
  // ---------------------------------------------------------------------------
  function viewSupplies() {
    const low = state.supplies.filter((s) => s.quantity <= s.minLevel).length
    const rows = state.supplies.map((s) => {
      const pct = Math.min(100, Math.round((s.quantity / Math.max(1, s.minLevel * 2)) * 100))
      const cls = s.quantity <= s.minLevel ? 'low' : (s.quantity <= s.minLevel * 1.5 ? 'warn' : '')
      const st = s.quantity <= s.minLevel ? '<span class="badge badge-low">Low stock</span>' : '<span class="badge badge-ok">In stock</span>'
      return '<tr>' +
        '<td><span class="cell-main">' + esc(s.name) + '</span><div class="cell-sub">' + esc(s.location) + '</div></td>' +
        '<td>' + esc(s.category) + '</td>' +
        '<td class="mono">' + s.quantity + ' ' + esc(s.unit) + '<div class="cell-sub">min ' + s.minLevel + '</div></td>' +
        '<td><div class="bar ' + cls + '"><span style="width:' + pct + '%"></span></div></td>' +
        '<td>' + st + '</td>' +
        '<td><div class="actions">' +
          '<button class="btn btn-xs btn-primary" onclick="openRestockModal(\'' + s.id + '\')">+ Restock</button>' +
          '<button class="btn btn-xs" onclick="consumeSupply(\'' + s.id + '\')">− Use 1</button>' +
          '<button class="btn btn-xs" onclick="openSupplyModal(\'' + s.id + '\')">Edit</button>' +
          '<button class="btn btn-xs btn-danger" onclick="deleteSupply(\'' + s.id + '\')">Delete</button>' +
        '</div></td></tr>'
    }).join('')

    return (
      '<div class="page-head"><div><h1>Supplies &amp; Stock</h1><p>Consumables that are not individual assets — paper, toner, lab consumables.</p></div>' +
      '<div class="spacer"></div>' + (low ? '<span class="badge badge-low">' + low + ' item(s) low</span>' : '') +
      '<button class="btn btn-primary" onclick="openSupplyModal()">+ Add supply</button></div>' +
      '<div class="panel"><div class="table-wrap"><table class="tbl"><thead><tr><th>Item</th><th>Category</th><th>Quantity</th><th>Stock level</th><th>Status</th><th>Actions</th></tr></thead><tbody>' +
      (rows || '<tr><td colspan="6" class="empty">No supplies yet.</td></tr>') +
      '</tbody></table></div></div>'
    )
  }

  // ---------------------------------------------------------------------------
  // View: Departments
  // ---------------------------------------------------------------------------
  function viewDepartments() {
    const cards = state.departments.map((d) => {
      const list = state.assets.filter((a) => a.departmentId === d.id)
      const by = (k) => list.filter((a) => assetState(a).key === k).length
      return '<div class="panel"><div class="panel-body">' +
        '<div style="display:flex;align-items:flex-start;gap:10px"><div><div style="font-size:18px;font-weight:800">' + esc(d.code) + '</div><div style="font-weight:600">' + esc(d.name) + '</div>' +
        '<div class="cell-sub">Head: ' + esc(d.head || '—') + '</div></div><div class="spacer" style="flex:1"></div>' +
        '<div class="actions"><button class="btn btn-xs" onclick="openDeptModal(\'' + d.id + '\')">Edit</button><button class="btn btn-xs btn-danger" onclick="deleteDept(\'' + d.id + '\')">Delete</button></div></div>' +
        '<div class="grid stats-grid" style="grid-template-columns:repeat(4,1fr);margin-top:14px;gap:8px">' +
          '<div><div class="stat-num" style="font-size:19px">' + list.length + '</div><div class="cell-sub">Assets</div></div>' +
          '<div><div class="stat-num" style="font-size:19px;color:var(--green)">' + by('available') + '</div><div class="cell-sub">Available</div></div>' +
          '<div><div class="stat-num" style="font-size:19px;color:var(--blue)">' + by('lent') + '</div><div class="cell-sub">On loan</div></div>' +
          '<div><div class="stat-num" style="font-size:19px;color:var(--amber)">' + (by('repair') + by('overdue')) + '</div><div class="cell-sub">Attention</div></div>' +
        '</div>' +
        '<div class="mt-16"><button class="btn btn-sm" onclick="ui.inventory.dept=\'' + d.id + '\';ui.inventory.q=\'\';ui.inventory.status=\'all\';ui.inventory.category=\'all\';location.hash=\'#/inventory\'">View assets →</button></div>' +
      '</div></div>'
    }).join('')
    return (
      '<div class="page-head"><div><h1>Departments &amp; Rooms</h1><p>Every asset belongs to a department and a room.</p></div>' +
      '<div class="spacer"></div><button class="btn btn-primary" onclick="openDeptModal()">+ Add department</button></div>' +
      '<div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(320px,1fr))">' + cards + '</div>'
    )
  }

  // ---------------------------------------------------------------------------
  // View: Reports
  // ---------------------------------------------------------------------------
  function viewReports() {
    const states = state.assets.map((a) => ({ a, st: assetState(a) }))
    const total = state.assets.length
    const cats = {}
    states.forEach((x) => { cats[x.a.category] = (cats[x.a.category] || 0) + 1 })
    const catRows = Object.keys(cats).sort((a, b) => cats[b] - cats[a]).map((c) =>
      '<li><span>' + esc(c) + '</span><span style="display:flex;align-items:center;gap:8px;min-width:160px"><div class="bar" style="flex:1"><span style="width:' + Math.round((cats[c] / total) * 100) + '%"></span></div><strong>' + cats[c] + '</strong></span></li>'
    ).join('')

    const deptRows = state.departments.map((d) => {
      const list = states.filter((x) => x.a.departmentId === d.id)
      const value = list.reduce((s, x) => s + (Number(x.a.price) || 0), 0)
      return '<tr><td><span class="cell-main">' + esc(d.code) + '</span><div class="cell-sub">' + esc(d.name) + '</div></td><td>' + list.length + '</td><td>' + list.filter((x) => x.st.key === 'available').length + '</td><td>' + list.filter((x) => x.st.key === 'lent' || x.st.key === 'overdue').length + '</td><td>' + list.filter((x) => x.st.key === 'repair').length + '</td><td>' + money(value) + '</td></tr>'
    }).join('')

    const statusCount = (k) => states.filter((x) => x.st.key === k).length

    return (
      '<div class="page-head"><div><h1>Reports</h1><p>Summary of inventory health and data backup.</p></div>' +
      '<div class="spacer"></div><button class="btn" onclick="exportJson()">Export JSON backup</button>' +
      '<label class="btn" style="margin:0">Import JSON<input type="file" accept="application/json,.json" onchange="importJsonFile(this)" style="display:none"></label></div>' +
      '<div class="grid stats-grid mb-16">' +
        '<div class="stat"><div class="stat-ico tone-teal">▤</div><div><div class="stat-num">' + total + '</div><div class="stat-label">Total assets</div></div></div>' +
        '<div class="stat"><div class="stat-ico tone-green">✓</div><div><div class="stat-num">' + statusCount('available') + '</div><div class="stat-label">Available</div></div></div>' +
        '<div class="stat"><div class="stat-ico tone-blue">⇄</div><div><div class="stat-num">' + (statusCount('lent') + statusCount('overdue')) + '</div><div class="stat-label">On loan</div></div></div>' +
        '<div class="stat"><div class="stat-ico tone-amber">⚒</div><div><div class="stat-num">' + statusCount('repair') + '</div><div class="stat-label">In repair</div></div></div>' +
        '<div class="stat"><div class="stat-ico tone-gray">▣</div><div><div class="stat-num">' + state.supplies.length + '</div><div class="stat-label">Supply items</div></div></div>' +
      '</div>' +
      '<div class="two-col-even mb-16">' +
        '<div class="panel"><div class="panel-head"><h2>Assets by category</h2></div><div class="panel-body"><ul class="kv-list">' + catRows + '</ul></div></div>' +
        '<div class="panel"><div class="panel-head"><h2>Status breakdown</h2></div><div class="panel-body">' +
          '<div class="legend mb-16"><span><i style="background:var(--green)"></i>Available ' + statusCount('available') + '</span><span><i style="background:var(--blue)"></i>On loan ' + statusCount('lent') + '</span><span><i style="background:var(--red)"></i>Overdue ' + statusCount('overdue') + '</span><span><i style="background:var(--amber)"></i>In repair ' + statusCount('repair') + '</span><span><i style="background:#94a3b8"></i>Retired ' + statusCount('retired') + '</span></div>' +
          '<p class="muted small">Loans recorded: ' + state.loans.length + ' · Repairs recorded: ' + state.repairs.length + ' · Departments: ' + state.departments.length + '</p>' +
        '</div></div>' +
      '</div>' +
      '<div class="panel mb-16"><div class="panel-head"><h2>Department summary</h2></div><div class="table-wrap"><table class="tbl"><thead><tr><th>Department</th><th>Assets</th><th>Available</th><th>On loan</th><th>In repair</th><th>Value</th></tr></thead><tbody>' + deptRows + '</tbody></table></div></div>' +
      '<div class="panel"><div class="panel-head"><h2>Compute engines</h2><div class="spacer"></div><span class="pill">Backend: Firebase RTDB</span></div>' +
        '<div class="panel-body"><div class="two-col-even">' +
          '<div style="border:1px solid var(--line);border-radius:10px;padding:14px">' +
            '<div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px"><strong>Rust (WebAssembly)</strong><button class="btn btn-primary btn-sm" onclick="runRustReport()">Run Rust engine</button></div>' +
            '<div id="rust-engine-out" class="muted small">Runs compiled <code>campuskit_core.wasm</code> directly in the browser on your live Firebase data.</div>' +
          '</div>' +
          '<div style="border:1px solid var(--line);border-radius:10px;padding:14px">' +
            '<div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px"><strong>Python (Pyodide)</strong><button class="btn btn-blue btn-sm" onclick="runPythonReport()">Run Python analytics</button></div>' +
            '<div id="python-engine-out" class="muted small">Lazy-loads Pyodide and executes <code>py/analytics.py</code> in the browser (first run downloads ~10–15 MB).</div>' +
          '</div>' +
        '</div></div>' +
      '</div>'
    )
  }

  async function runRustReport() {
    const out = $('#rust-engine-out')
    if (!out) return
    if (!window.CampusKitEngines) { out.innerHTML = '<span style="color:var(--red)">Engine loader not available.</span>'; return }
    out.textContent = 'Running Rust WASM module...'
    try {
      const r = await window.CampusKitEngines.runRustEngine(state, todayStr(), assetState)
      out.innerHTML =
        '<ul class="kv-list">' +
          '<li><span>Health score</span><strong>' + esc(r.healthScore) + ' / 100</strong></li>' +
          '<li><span>Active asset value</span><strong>' + money(r.totalActiveValue) + '</strong></li>' +
          '<li><span>Est. book value (15%/yr dep.)</span><strong>' + money(r.bookValue) + '</strong></li>' +
          '<li><span>Avg. active asset value</span><strong>' + money(r.avgActiveValue) + '</strong></li>' +
          '<li><span>Active / Retired</span><strong>' + r.activeCount + ' / ' + r.retiredCount + '</strong></li>' +
        '</ul>' +
        '<p class="muted small mb-0" style="margin-top:8px">Executed by ' + esc(r.engine) + ' in ' + r.elapsedMs + ' ms</p>'
    } catch (e) {
      out.innerHTML = '<span style="color:var(--red)">Could not run Rust WASM: ' + esc(e && e.message ? e.message : e) + '</span>'
    }
  }

  async function runPythonReport() {
    const out = $('#python-engine-out')
    if (!out) return
    if (!window.CampusKitEngines) { out.innerHTML = '<span style="color:var(--red)">Engine loader not available.</span>'; return }
    out.textContent = 'Loading Python runtime (Pyodide) and running analytics.py...'
    try {
      const r = await window.CampusKitEngines.runPythonAnalytics(state, todayStr())
      const deptStr = (r.topDepartments || []).map((d) => esc(d.code) + ' (' + money(d.value) + ')').join(', ') || '—'
      out.innerHTML =
        '<ul class="kv-list">' +
          '<li><span>Utilization rate</span><strong>' + r.utilizationPct + '%</strong></li>' +
          '<li><span>Overdue loan rate</span><strong>' + r.overdueRatePct + '%</strong></li>' +
          '<li><span>Repair rate</span><strong>' + r.repairRatePct + '%</strong></li>' +
          '<li><span>Top category</span><strong>' + esc(r.topCategory) + ' (' + r.topCategorySharePct + '%)</strong></li>' +
          '<li><span>Low-stock shortfall</span><strong>' + r.lowStockItems + ' item(s) · ' + r.lowStockShortfall + ' unit(s)</strong></li>' +
          '<li><span>Top depts by value</span><strong>' + deptStr + '</strong></li>' +
        '</ul>' +
        '<p class="muted small mb-0" style="margin-top:8px">Executed by ' + esc(r.engine) + ' in ' + r.elapsedMs + ' ms</p>'
    } catch (e) {
      out.innerHTML = '<span style="color:var(--red)">Could not run Python analytics: ' + esc(e && e.message ? e.message : e) + '</span>'
    }
  }

  // ---------------------------------------------------------------------------
  // Actions: assets
  // ---------------------------------------------------------------------------
  function openAssetModal(id) {
    const a = id ? assetById(id) : null
    const cats = Array.from(new Set(state.assets.map((x) => x.category))).sort()
    const body =
      '<div class="form-row">' +
        '<div class="field"><label>Inventory code *</label><input type="text" name="code" required value="' + esc(a ? a.code : 'CK-' + String(state.assets.length + 1).padStart(4, '0')) + '"></div>' +
        '<div class="field"><label>Category *</label><input type="text" name="category" list="cat-list" required value="' + esc(a ? a.category : '') + '" placeholder="e.g. Computers">' +
          '<datalist id="cat-list">' + cats.map((c) => '<option value="' + esc(c) + '">').join('') + '</datalist></div>' +
      '</div>' +
      '<div class="field"><label>Asset name *</label><input type="text" name="name" required value="' + esc(a ? a.name : '') + '" placeholder="e.g. Dell Latitude Laptop"></div>' +
      '<div class="form-row">' +
        '<div class="field"><label>Model</label><input type="text" name="model" value="' + esc(a ? a.model : '') + '"></div>' +
        '<div class="field"><label>Serial number</label><input type="text" name="serial" value="' + esc(a ? a.serial : '') + '"></div>' +
      '</div>' +
      '<div class="form-row">' +
        '<div class="field"><label>Department *</label><select name="departmentId" required>' +
          state.departments.map((d) => '<option value="' + d.id + '"' + (a && a.departmentId === d.id ? ' selected' : '') + '>' + esc(d.code) + ' — ' + esc(d.name) + '</option>').join('') +
        '</select></div>' +
        '<div class="field"><label>Room / Location</label><input type="text" name="room" value="' + esc(a ? a.room : '') + '" placeholder="e.g. CSE Lab-1"></div>' +
      '</div>' +
      '<div class="form-row-3">' +
        '<div class="field"><label>Condition</label><select name="condition">' + ['Excellent', 'Good', 'Fair', 'Poor'].map((c) => '<option' + (a && a.condition === c ? ' selected' : '') + '>' + c + '</option>').join('') + '</select></div>' +
        '<div class="field"><label>Purchase date</label><input type="date" name="purchaseDate" value="' + esc(a ? a.purchaseDate || '' : todayStr()) + '"></div>' +
        '<div class="field"><label>Price (₹)</label><input type="number" name="price" min="0" step="1" value="' + esc(a ? a.price : '') + '"></div>' +
      '</div>' +
      '<div class="form-row">' +
        '<div class="field"><label>Record status</label><select name="status"><option value="active"' + (a && a.status === 'retired' ? '' : ' selected') + '>Active</option><option value="retired"' + (a && a.status === 'retired' ? ' selected' : '') + '>Retired</option></select></div>' +
        '<div class="field"><label>&nbsp;</label><div class="hint">Retired assets stay in history but cannot be lent.</div></div>' +
      '</div>' +
      '<div class="field"><label>Notes</label><textarea name="notes">' + esc(a ? a.notes : '') + '</textarea></div>'

    openModal({
      title: a ? 'Edit asset · ' + a.code : 'Add new asset',
      body, submitLabel: a ? 'Save changes' : 'Add asset', wide: true,
      onSubmit(fd) {
        const data = {
          code: val(fd, 'code'), name: val(fd, 'name'), model: val(fd, 'model'), category: val(fd, 'category'),
          serial: val(fd, 'serial'), departmentId: val(fd, 'departmentId'), room: val(fd, 'room'),
          condition: val(fd, 'condition'), purchaseDate: val(fd, 'purchaseDate'), price: val(fd, 'price'),
          status: val(fd, 'status'), notes: val(fd, 'notes')
        }
        if (!data.code || !data.name || !data.category || !data.departmentId) { toast('Please fill all required fields.', 'error'); return }
        if (state.assets.some((x) => x.code.toLowerCase() === data.code.toLowerCase() && (!a || x.id !== a.id))) { toast('Inventory code already exists.', 'error'); return }
        if (a) {
          Object.assign(a, data)
          log('Asset ' + a.code + ' (' + a.name + ') updated.')
          toast('Asset updated.', 'success')
        } else {
          const n = { id: uid('ast'), ...data }
          state.assets.push(n)
          log('Asset ' + n.code + ' (' + n.name + ') added.')
          toast('Asset added.', 'success')
        }
        save(); closeModal(); render()
      }
    })
  }

  function deleteAsset(id) {
    const a = assetById(id)
    if (!a) return
    if (activeLoanFor(id)) { toast('Cannot delete: asset is on loan.', 'error'); return }
    openModal({
      title: 'Delete asset', body: '<p>Delete <strong>' + esc(a.code) + ' — ' + esc(a.name) + '</strong>? Its loan and repair history will also be removed.</p>',
      submitLabel: 'Delete', danger: true,
      onSubmit() {
        state.assets = state.assets.filter((x) => x.id !== id)
        state.loans = state.loans.filter((l) => l.assetId !== id)
        state.repairs = state.repairs.filter((r) => r.assetId !== id)
        log('Asset ' + a.code + ' deleted.')
        save(); closeModal(); toast('Asset deleted.', 'success')
        location.hash = '#/inventory'
        render()
      }
    })
  }

  // ---------------------------------------------------------------------------
  // Actions: lending
  // ---------------------------------------------------------------------------
  function openLendModal(assetId) {
    const avail = state.assets.filter((a) => assetState(a).key === 'available')
    if (!avail.length) { toast('No available assets to lend.', 'error'); return }
    const selId = assetId || avail[0].id
    const body =
      '<div class="field"><label>Asset *</label><select name="assetId" required>' +
        avail.map((a) => '<option value="' + a.id + '"' + (a.id === selId ? ' selected' : '') + '>' + esc(a.code) + ' — ' + esc(a.name) + ' (' + esc(a.room) + ')</option>').join('') +
      '</select></div>' +
      '<div class="form-row">' +
        '<div class="field"><label>Borrower name *</label><input type="text" name="borrower" required placeholder="e.g. M. Kiran"></div>' +
        '<div class="field"><label>Borrower department</label><input type="text" name="borrowerDept" placeholder="e.g. CSE"></div>' +
      '</div>' +
      '<div class="form-row">' +
        '<div class="field"><label>Email / ID</label><input type="text" name="borrowerEmail" placeholder="optional"></div>' +
        '<div class="field"><label>Due date *</label><input type="date" name="dueAt" required value="' + addDays(7) + '" min="' + todayStr() + '"></div>' +
      '</div>' +
      '<div class="field"><label>Notes / purpose</label><input type="text" name="notes" placeholder="e.g. Final year project"></div>'
    openModal({
      title: 'Lend asset', body, submitLabel: 'Confirm hand-over', wide: true,
      onSubmit(fd) {
        const id = val(fd, 'assetId')
        const a = assetById(id)
        const borrower = val(fd, 'borrower')
        const dueAt = val(fd, 'dueAt')
        if (!a) { toast('Asset not found.', 'error'); return }
        if (assetState(a).key !== 'available') { toast('Asset is not available.', 'error'); return }
        if (!borrower || !dueAt) { toast('Borrower and due date are required.', 'error'); return }
        const loan = { id: uid('loan'), assetId: id, borrower, borrowerDept: val(fd, 'borrowerDept'), borrowerEmail: val(fd, 'borrowerEmail'), lentAt: todayStr(), dueAt, returnedAt: null, notes: val(fd, 'notes') }
        state.loans.push(loan)
        log(a.code + ' lent to ' + borrower + (loan.borrowerDept ? ' (' + loan.borrowerDept + ')' : '') + ', due ' + fmtDate(dueAt) + '.')
        save(); closeModal(); toast('Asset lent to ' + borrower + '.', 'success'); render()
      }
    })
  }

  function returnLoan(loanId) {
    const loan = state.loans.find((l) => l.id === loanId)
    if (!loan) return
    if (loan.returnedAt) { toast('Already returned.', 'error'); return }
    openModal({
      title: 'Return asset', submitLabel: 'Confirm return',
      body: '<p>Mark <strong>' + esc(loan.borrower) + '</strong>\'s loan as returned?</p>' +
        '<div class="field"><label>Return note (optional)</label><input type="text" name="note" placeholder="e.g. returned in good condition"></div>',
      onSubmit(fd) {
        loan.returnedAt = todayStr()
        const a = assetById(loan.assetId)
        log((a ? a.code : 'Asset') + ' returned by ' + loan.borrower + '.' + (val(fd, 'note') ? ' ' + val(fd, 'note') : ''))
        save(); closeModal(); toast('Asset returned.', 'success'); render()
      }
    })
  }

  // ---------------------------------------------------------------------------
  // Actions: repairs
  // ---------------------------------------------------------------------------
  function openRepairModal(assetId) {
    const list = state.assets.filter((a) => a.status !== 'retired' && !activeLoanFor(a.id))
    if (!list.length) { toast('No assets available to report.', 'error'); return }
    const selId = assetId || list[0].id
    const body =
      '<div class="field"><label>Asset *</label><select name="assetId" required>' +
        list.map((a) => '<option value="' + a.id + '"' + (a.id === selId ? ' selected' : '') + '>' + esc(a.code) + ' — ' + esc(a.name) + ' (' + esc(a.room) + ')</option>').join('') +
      '</select></div>' +
      '<div class="field"><label>What is wrong? *</label><textarea name="issue" required placeholder="Describe the fault…"></textarea></div>' +
      '<div class="form-row">' +
        '<div class="field"><label>Reported by</label><input type="text" name="reportedBy" placeholder="Your name"></div>' +
        '<div class="field"><label>Assign technician (optional)</label><input type="text" name="technician" placeholder="e.g. Ravi Kumar"></div>' +
      '</div>'
    openModal({
      title: 'Report an issue', body, submitLabel: 'Report issue', wide: true,
      onSubmit(fd) {
        const id = val(fd, 'assetId')
        const a = assetById(id)
        const issue = val(fd, 'issue')
        if (!a || !issue) { toast('Asset and issue are required.', 'error'); return }
        if (openRepairsFor(id).length) { toast('This asset already has an open repair.', 'error'); return }
        state.repairs.push({ id: uid('rep'), assetId: id, issue, reportedBy: val(fd, 'reportedBy'), reportedAt: todayStr(), status: 'open', technician: val(fd, 'technician'), resolution: '', resolvedAt: null })
        log('Repair reported on ' + a.code + ' (' + a.name + ').')
        save(); closeModal(); toast('Repair reported.', 'success'); render()
      }
    })
  }

  function startRepair(id) {
    const r = state.repairs.find((x) => x.id === id)
    if (!r) return
    r.status = 'in_progress'
    const a = assetById(r.assetId)
    log('Repair started on ' + (a ? a.code : 'asset') + '.')
    save(); toast('Repair marked in progress.', 'success'); render()
  }

  function openResolveRepair(id) {
    const r = state.repairs.find((x) => x.id === id)
    if (!r) return
    const a = assetById(r.assetId)
    const body =
      '<p>Resolve repair for <strong>' + esc(a ? a.code + ' — ' + a.name : 'asset') + '</strong>.</p>' +
      '<div class="field"><label>Technician</label><input type="text" name="technician" value="' + esc(r.technician || '') + '"></div>' +
      '<div class="field"><label>What was done? *</label><textarea name="resolution" required placeholder="Describe the fix…"></textarea></div>'
    openModal({
      title: 'Resolve repair', body, submitLabel: 'Mark resolved',
      onSubmit(fd) {
        const res = val(fd, 'resolution')
        if (!res) { toast('Please describe the fix.', 'error'); return }
        r.status = 'resolved'; r.resolution = res; r.technician = val(fd, 'technician'); r.resolvedAt = todayStr()
        log('Repair resolved on ' + (a ? a.code : 'asset') + '.')
        save(); closeModal(); toast('Repair resolved — asset is available again.', 'success'); render()
      }
    })
  }

  // ---------------------------------------------------------------------------
  // Actions: supplies
  // ---------------------------------------------------------------------------
  function openSupplyModal(id) {
    const s = id ? state.supplies.find((x) => x.id === id) : null
    const body =
      '<div class="field"><label>Item name *</label><input type="text" name="name" required value="' + esc(s ? s.name : '') + '"></div>' +
      '<div class="form-row">' +
        '<div class="field"><label>Category</label><input type="text" name="category" value="' + esc(s ? s.category : '') + '" placeholder="e.g. Stationery"></div>' +
        '<div class="field"><label>Unit</label><input type="text" name="unit" value="' + esc(s ? s.unit : 'piece') + '"></div>' +
      '</div>' +
      '<div class="form-row-3">' +
        '<div class="field"><label>Quantity *</label><input type="number" name="quantity" min="0" required value="' + esc(s ? s.quantity : 0) + '"></div>' +
        '<div class="field"><label>Minimum level *</label><input type="number" name="minLevel" min="0" required value="' + esc(s ? s.minLevel : 5) + '"></div>' +
        '<div class="field"><label>Location</label><input type="text" name="location" value="' + esc(s ? s.location : '') + '"></div>' +
      '</div>'
    openModal({
      title: s ? 'Edit supply' : 'Add supply', body, submitLabel: s ? 'Save changes' : 'Add supply', wide: true,
      onSubmit(fd) {
        const data = { name: val(fd, 'name'), category: val(fd, 'category') || 'General', unit: val(fd, 'unit') || 'piece', quantity: Number(val(fd, 'quantity')) || 0, minLevel: Number(val(fd, 'minLevel')) || 0, location: val(fd, 'location') }
        if (!data.name) { toast('Item name is required.', 'error'); return }
        if (s) { Object.assign(s, data); log('Supply "' + s.name + '" updated.'); toast('Supply updated.', 'success') }
        else { state.supplies.push({ id: uid('sup'), ...data }); log('Supply "' + data.name + '" added.'); toast('Supply added.', 'success') }
        save(); closeModal(); render()
      }
    })
  }

  function openRestockModal(id) {
    const s = state.supplies.find((x) => x.id === id)
    if (!s) return
    openModal({
      title: 'Restock · ' + s.name, submitLabel: 'Add stock',
      body: '<p>Current stock: <strong>' + s.quantity + ' ' + esc(s.unit) + '</strong></p><div class="field"><label>Quantity to add *</label><input type="number" name="qty" min="1" value="10" required></div>',
      onSubmit(fd) {
        const qty = Number(val(fd, 'qty')) || 0
        if (qty <= 0) { toast('Enter a positive quantity.', 'error'); return }
        s.quantity += qty
        log('Restocked "' + s.name + '" (+' + qty + ' ' + s.unit + ').')
        save(); closeModal(); toast('Stock updated.', 'success'); render()
      }
    })
  }

  function consumeSupply(id) {
    const s = state.supplies.find((x) => x.id === id)
    if (!s) return
    if (s.quantity <= 0) { toast('Out of stock.', 'error'); return }
    s.quantity -= 1
    if (s.quantity <= s.minLevel) log('Supply "' + s.name + '" is at/below minimum level (' + s.quantity + ' ' + s.unit + ').')
    save(); toast('Used 1 ' + s.unit + ' of ' + s.name + '.', 'success'); render()
  }

  function deleteSupply(id) {
    const s = state.supplies.find((x) => x.id === id)
    if (!s) return
    openModal({
      title: 'Delete supply', submitLabel: 'Delete', danger: true,
      body: '<p>Delete <strong>' + esc(s.name) + '</strong> from supplies?</p>',
      onSubmit() {
        state.supplies = state.supplies.filter((x) => x.id !== id)
        log('Supply "' + s.name + '" deleted.')
        save(); closeModal(); toast('Supply deleted.', 'success'); render()
      }
    })
  }

  // ---------------------------------------------------------------------------
  // Actions: departments
  // ---------------------------------------------------------------------------
  function openDeptModal(id) {
    const d = id ? deptById(id) : null
    const body =
      '<div class="form-row">' +
        '<div class="field"><label>Code *</label><input type="text" name="code" required value="' + esc(d ? d.code : '') + '" placeholder="e.g. CSE"></div>' +
        '<div class="field"><label>Head of department</label><input type="text" name="head" value="' + esc(d ? d.head : '') + '"></div>' +
      '</div>' +
      '<div class="field"><label>Department name *</label><input type="text" name="name" required value="' + esc(d ? d.name : '') + '" placeholder="e.g. Computer Science & Engineering"></div>'
    openModal({
      title: d ? 'Edit department' : 'Add department', body, submitLabel: d ? 'Save changes' : 'Add department',
      onSubmit(fd) {
        const code = val(fd, 'code'), name = val(fd, 'name')
        if (!code || !name) { toast('Code and name are required.', 'error'); return }
        if (state.departments.some((x) => x.code.toLowerCase() === code.toLowerCase() && (!d || x.id !== d.id))) { toast('Department code already exists.', 'error'); return }
        if (d) { d.code = code; d.name = name; d.head = val(fd, 'head'); log('Department ' + code + ' updated.'); toast('Department updated.', 'success') }
        else { state.departments.push({ id: uid('dep'), code, name, head: val(fd, 'head') }); log('Department ' + code + ' added.'); toast('Department added.', 'success') }
        save(); closeModal(); render()
      }
    })
  }

  function deleteDept(id) {
    const d = deptById(id)
    if (!d) return
    const used = state.assets.filter((a) => a.departmentId === id).length
    if (used) { toast('Cannot delete: ' + used + ' asset(s) belong to this department.', 'error'); return }
    openModal({
      title: 'Delete department', submitLabel: 'Delete', danger: true,
      body: '<p>Delete department <strong>' + esc(d.code) + ' — ' + esc(d.name) + '</strong>?</p>',
      onSubmit() {
        state.departments = state.departments.filter((x) => x.id !== id)
        log('Department ' + d.code + ' deleted.')
        save(); closeModal(); toast('Department deleted.', 'success'); render()
      }
    })
  }

  // ---------------------------------------------------------------------------
  // QR actions (global for inline handlers)
  // ---------------------------------------------------------------------------
  function downloadAssetQr(id) {
    const a = assetById(id)
    if (!a) return
    downloadDataUrl('campuskit-qr-' + a.code + '.png', qrPngDataUrl(qrUrlFor(a), 10))
    toast('QR PNG downloaded.', 'success')
  }

  function copyAssetLink(id) {
    const a = assetById(id)
    if (!a) return
    const url = qrUrlFor(a)
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(() => toast('Link copied.', 'success'), () => window.prompt('Copy this link:', url))
    } else window.prompt('Copy this link:', url)
  }

  function openQrModal(id) {
    const a = assetById(id)
    if (!a) return
    const url = qrUrlFor(a)
    openModal({
      title: 'QR code · ' + a.code, submitLabel: 'Done',
      body: '<div class="qr-preview-wrap">' + qrBox(url, 220) +
        '<div class="center"><div class="mono" style="font-weight:700;font-size:16px">' + esc(a.code) + '</div><div class="muted small">' + esc(a.name) + '</div>' +
        '<div class="muted small" style="word-break:break-all;max-width:340px">' + esc(url) + '</div></div>' +
        '<div class="qr-actions center"><button type="button" class="btn btn-primary btn-sm" onclick="printLabels([\'' + a.id + '\'])">Print QR label</button>' +
        '<button type="button" class="btn btn-sm" onclick="downloadAssetQr(\'' + a.id + '\')">Download PNG</button>' +
        '<button type="button" class="btn btn-sm" onclick="copyAssetLink(\'' + a.id + '\')">Copy link</button></div></div>',
      onSubmit() { closeModal() }
    })
  }

  // ---------------------------------------------------------------------------
  // Camera / image scanning
  // ---------------------------------------------------------------------------
  async function startScan() {
    if (!('BarcodeDetector' in window)) {
      toast('This browser cannot detect QR from camera. Enter the code manually or scan the printed QR with your phone.', 'error')
      return
    }
    if (ui.scan.active) return
    let stream
    try {
      stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' }, audio: false })
    } catch (e) {
      toast('Camera unavailable: ' + (e && e.message ? e.message : e), 'error')
      return
    }
    const video = $('#scan-video')
    const ph = $('#scan-placeholder')
    if (!video) { stream.getTracks().forEach((t) => t.stop()); return }
    ui.scan.stream = stream
    video.srcObject = stream
    video.classList.add('live')
    if (ph) ph.style.display = 'none'
    try { await video.play() } catch (e) { /* ignore */ }
    const startBtn = $('#scan-start'), stopBtn = $('#scan-stop')
    if (startBtn) startBtn.style.display = 'none'
    if (stopBtn) stopBtn.style.display = ''
    let detector
    try { detector = new BarcodeDetector({ formats: ['qr_code'] }) } catch (e) { detector = new BarcodeDetector() }
    ui.scan.active = true
    ui.scan.timer = setInterval(async () => {
      if (!ui.scan.active || !video.videoWidth) return
      try {
        const codes = await detector.detect(video)
        if (codes && codes.length) {
          const raw = codes[0].rawValue
          stopScan()
          handleScannedText(raw)
        }
      } catch (e) { /* ignore frame errors */ }
    }, 350)
  }

  function stopScan() {
    ui.scan.active = false
    if (ui.scan.timer) { clearInterval(ui.scan.timer); ui.scan.timer = null }
    if (ui.scan.stream) { ui.scan.stream.getTracks().forEach((t) => t.stop()); ui.scan.stream = null }
    const video = $('#scan-video')
    if (video) { video.srcObject = null; video.classList.remove('live') }
    const ph = $('#scan-placeholder')
    if (ph) ph.style.display = ''
    const startBtn = $('#scan-start'), stopBtn = $('#scan-stop')
    if (startBtn) startBtn.style.display = ''
    if (stopBtn) stopBtn.style.display = 'none'
  }

  async function scanImageFile(input) {
    const file = input && input.files && input.files[0]
    input.value = ''
    if (!file) return
    if (!('BarcodeDetector' in window)) { toast('Image QR detection is not supported in this browser. Enter the code manually.', 'error'); return }
    try {
      const detector = new BarcodeDetector({ formats: ['qr_code'] })
      const bitmap = await createImageBitmap(file)
      const codes = await detector.detect(bitmap)
      if (codes && codes.length) handleScannedText(codes[0].rawValue)
      else toast('No QR code found in that image.', 'error')
    } catch (e) {
      toast('Could not read image: ' + (e && e.message ? e.message : e), 'error')
    }
  }

  function handleScannedText(text) {
    const t = String(text || '').trim()
    if (!t) return
    let asset = null
    const m = t.match(/#\/asset\/([A-Za-z0-9_-]+)/)
    if (m) asset = assetById(m[1])
    if (!asset) asset = state.assets.find((a) => a.code.toLowerCase() === t.toLowerCase())
    if (!asset) asset = state.assets.find((a) => a.id === t)
    if (!asset) { toast('No asset found for: ' + t.slice(0, 60), 'error'); return }
    toast('Found ' + asset.code + ' — ' + asset.name, 'success')
    if (location.hash === '#/asset/' + asset.id) render(); else location.hash = '#/asset/' + asset.id
  }

  // ---------------------------------------------------------------------------
  // Export / import / reset
  // ---------------------------------------------------------------------------
  function exportInventoryCsv() {
    const rows = [['Code', 'Name', 'Model', 'Category', 'Serial', 'Department', 'Room', 'Status', 'Condition', 'Purchase date', 'Price', 'Notes']]
    filteredAssets().forEach((a) => rows.push([a.code, a.name, a.model, a.category, a.serial, deptName(a.departmentId), a.room, assetState(a).label, a.condition, a.purchaseDate, a.price, a.notes]))
    const csv = rows.map((r) => r.map((c) => '"' + String(c == null ? '' : c).replace(/"/g, '""') + '"').join(',')).join('\r\n')
    downloadDataUrl('campuskit-inventory-' + todayStr() + '.csv', 'data:text/csv;charset=utf-8,' + encodeURIComponent(csv))
    toast('Inventory CSV exported.', 'success')
  }

  function exportJson() {
    const blob = new Blob([JSON.stringify(state, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    downloadDataUrl('campuskit-backup-' + todayStr() + '.json', url)
    setTimeout(() => URL.revokeObjectURL(url), 1500)
    toast('Backup downloaded.', 'success')
  }

  function importJsonFile(input) {
    const file = input && input.files && input.files[0]
    input.value = ''
    if (!file) return
    const reader = new FileReader()
    reader.onload = () => {
      try {
        const data = JSON.parse(reader.result)
        if (!data || !Array.isArray(data.assets)) throw new Error('Not a CampusKit backup')
        state = data
        state.loans = state.loans || []; state.repairs = state.repairs || []; state.supplies = state.supplies || []; state.departments = state.departments || []; state.activity = state.activity || []
        log('Data imported from backup file.')
        save(); toast('Backup imported.', 'success'); render()
      } catch (e) { toast('Import failed: ' + e.message, 'error') }
    }
    reader.readAsText(file)
  }

  function resetDemo() {
    openModal({
      title: 'Reset demo data', submitLabel: 'Reset', danger: true,
      body: '<p>This replaces all current data in this browser with the original demo data. Continue?</p>',
      onSubmit() {
        state = seedState(); save(); closeModal(); toast('Demo data restored.', 'success'); location.hash = '#/dashboard'; render()
      }
    })
  }

  // ---------------------------------------------------------------------------
  // Expose handlers used by inline HTML
  // ---------------------------------------------------------------------------
  Object.assign(window, {
    ui, render, openModal, toast,
    openAssetModal, deleteAsset, openLendModal, returnLoan, openRepairModal, startRepair, openResolveRepair,
    openSupplyModal, openRestockModal, consumeSupply, deleteSupply,
    openDeptModal, deleteDept, openQrModal, downloadAssetQr, copyAssetLink,
    startScan, stopScan, scanImageFile, handleScannedText,
    printLabels, printLabelSheet, updateLabelCount,
    exportInventoryCsv, exportJson, importJsonFile, resetDemo,
    runRustReport, runPythonReport,
    assetState, qrUrlFor
  })

  // ---------------------------------------------------------------------------
  // Boot
  // ---------------------------------------------------------------------------
  window.addEventListener('hashchange', render)
  if (!location.hash) location.replace('#/dashboard')
  render()
  initFirebaseSync()
})()
