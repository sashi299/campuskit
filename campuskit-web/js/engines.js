/* CampusKit browser compute engines:
 * - Rust (WebAssembly): loads ./wasm/campuskit_core.wasm (built via GitHub Actions)
 * - Python (Pyodide): lazy-loads Pyodide and executes ./py/analytics.py in the browser
 * Backend remains Firebase Realtime Database.
 */
;(function () {
  'use strict'

  let wasmExports = null
  let pyodidePromise = null
  let pySourcePromise = null

  async function loadRustWasm() {
    if (wasmExports) return wasmExports
    const url = 'wasm/campuskit_core.wasm?v=1'
    const resp = await fetch(url, { cache: 'no-cache' })
    if (!resp.ok) throw new Error('WASM binary not found (HTTP ' + resp.status + ')')
    const bytes = await resp.arrayBuffer()
    const { instance } = await WebAssembly.instantiate(bytes, {})
    wasmExports = instance.exports
    return wasmExports
  }

  function yearsSince(dateStr, today) {
    if (!dateStr) return 0
    const a = new Date(dateStr + 'T00:00:00')
    const b = new Date(today + 'T00:00:00')
    if (isNaN(a) || isNaN(b)) return 0
    return Math.max(0, (b - a) / (365.25 * 86400000))
  }

  async function runRustEngine(state, today, assetStateFn) {
    const t0 = performance.now()
    const wasm = await loadRustWasm()
    const assets = state.assets || []
    const len = assets.length

    const pricesPtr = wasm.alloc_f64(len)
    const agesPtr = wasm.alloc_f64(len)
    const flagsPtr = wasm.alloc_u8(len)

    try {
      const pricesView = new Float64Array(wasm.memory.buffer, pricesPtr, len)
      const agesView = new Float64Array(wasm.memory.buffer, agesPtr, len)
      const flagsView = new Uint8Array(wasm.memory.buffer, flagsPtr, len)

      let available = 0
      let overdue = 0
      let inRepair = 0
      for (let i = 0; i < len; i++) {
        const a = assets[i]
        const st = assetStateFn(a)
        pricesView[i] = Number(a.price) || 0
        agesView[i] = yearsSince(a.purchaseDate, today)
        flagsView[i] = a.status === 'retired' ? 0 : 1
        if (st.key === 'available') available++
        else if (st.key === 'overdue') overdue++
        else if (st.key === 'repair') inRepair++
      }

      const lowStock = (state.supplies || []).filter((s) => Number(s.quantity) < Number(s.minLevel)).length
      const activeCount = wasm.count_flag(flagsPtr, len, 1)
      const retiredCount = wasm.count_flag(flagsPtr, len, 0)
      const totalActiveValue = wasm.sum_active_value(pricesPtr, flagsPtr, len)
      const avgActiveValue = wasm.avg_active_value(pricesPtr, flagsPtr, len)
      const bookValue = wasm.estimate_book_value(pricesPtr, agesPtr, flagsPtr, len, 0.15)
      const healthScore = wasm.health_score(activeCount, available, overdue, inRepair, lowStock)

      return {
        engine: 'Rust (WebAssembly)',
        activeCount,
        retiredCount,
        totalActiveValue: Math.round(totalActiveValue),
        avgActiveValue: Math.round(avgActiveValue),
        bookValue: Math.round(bookValue),
        healthScore,
        elapsedMs: Number((performance.now() - t0).toFixed(2))
      }
    } finally {
      wasm.dealloc_f64(pricesPtr, len)
      wasm.dealloc_f64(agesPtr, len)
      wasm.dealloc_u8(flagsPtr, len)
    }
  }

  function loadScript(src) {
    return new Promise((resolve, reject) => {
      const existing = document.querySelector('script[src="' + src + '"]')
      if (existing) {
        if (existing.dataset.loaded === '1') return resolve()
        existing.addEventListener('load', resolve, { once: true })
        existing.addEventListener('error', () => reject(new Error('Failed to load ' + src)), { once: true })
        return
      }
      const s = document.createElement('script')
      s.src = src
      s.onload = () => { s.dataset.loaded = '1'; resolve() }
      s.onerror = () => reject(new Error('Failed to load ' + src))
      document.head.appendChild(s)
    })
  }

  async function ensurePyodide() {
    if (!pyodidePromise) {
      pyodidePromise = (async () => {
        await loadScript('https://cdn.jsdelivr.net/pyodide/v0.26.4/full/pyodide.js')
        const pyodide = await window.loadPyodide({
          indexURL: 'https://cdn.jsdelivr.net/pyodide/v0.26.4/full/'
        })
        return pyodide
      })()
    }
    return pyodidePromise
  }

  async function ensurePythonSource() {
    if (!pySourcePromise) {
      pySourcePromise = fetch('py/analytics.py?v=1', { cache: 'no-cache' }).then((r) => {
        if (!r.ok) throw new Error('Python module not found (HTTP ' + r.status + ')')
        return r.text()
      })
    }
    return pySourcePromise
  }

  async function runPythonAnalytics(state, today) {
    const t0 = performance.now()
    const [pyodide, code] = await Promise.all([ensurePyodide(), ensurePythonSource()])
    await pyodide.runPythonAsync(code)
    pyodide.globals.set('_ck_state_json', JSON.stringify(state))
    pyodide.globals.set('_ck_today', today)
    const raw = await pyodide.runPythonAsync('analyze_inventory(_ck_state_json, _ck_today)')
    const parsed = JSON.parse(raw)
    parsed.engine = 'Python (Pyodide 0.26)'
    parsed.elapsedMs = Number((performance.now() - t0).toFixed(1))
    return parsed
  }

  window.CampusKitEngines = { runRustEngine, runPythonAnalytics }
})()
