/* ================================================================
   Desktop bridge (3.0 alpha). Only in the desktop build: build.py --desktop puts this ahead of the app.

   The app already knows how to work with files through the browser's File System Access API
   (showOpenFilePicker, showSaveFilePicker, file handles). In the desktop app those calls are answered by
   Anabasis's own small Rust side instead, so open, save, autosave and recent files work unchanged.

   What the page can ask the Rust side for is deliberately narrow (desktop/src/lib.rs):
     pick_open / pick_save   show the system's own Open or Save dialog
     read_file / write_file  read or write a file the writer picked in one of those dialogs
     take_opened             files opened by double-click or "Open with Anabasis"
   The page never sees or sends a path. Each file the writer picks becomes a token, and the Rust side refuses
   any token it didn't hand out. Writes go to a temporary file first, then replace the original in one step.
   ================================================================ */
(function () {
  const T = window.__TAURI__;
  if (!T || !T.core) return; // not the desktop app: the browser's own file handling stays in place
  const invoke = T.core.invoke;
  const abort = () => { const e = new Error('The dialog was closed.'); e.name = 'AbortError'; return e; };
  const b64 = bytes => { let s = ''; for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000)); return btoa(s); };
  const unb64 = s => { const bin = atob(s), out = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i); return out; };
  // the dialogs' file-type list, from the app's own { description, accept: { mime: [exts] } }
  const filters = types => (types || []).map(t => ({ name: String(t.description || 'Files'), extensions: [].concat(...Object.values(t.accept || {})).map(x => String(x).replace(/^\./, '')).filter(Boolean) })).filter(f => f.extensions.length);

  /* A handle the app can keep: its data fields survive being stored in IndexedDB (the recent-files list); its
     methods come back through rehydrate(). */
  class DesktopHandle {
    constructor(token, name) { this.anbToken = token; this.name = name; this.kind = 'file'; }
    async getFile() {
      const r = await invoke('read_file', { token: this.anbToken });
      return new File([unb64(r)], this.name);
    }
    async createWritable() {
      const parts = [], token = this.anbToken;
      return {
        write: async d => { parts.push(d instanceof Blob ? new Uint8Array(await d.arrayBuffer()) : typeof d === 'string' ? new TextEncoder().encode(d) : new Uint8Array(d.buffer || d)); },
        close: async () => {
          const n = parts.reduce((a, p) => a + p.length, 0), all = new Uint8Array(n); let o = 0;
          parts.forEach(p => { all.set(p, o); o += p.length; });
          await invoke('write_file', { token, data: b64(all) });
        },
        abort: async () => { parts.length = 0; },
      };
    }
    async queryPermission() { return (await invoke('known', { token: this.anbToken })) ? 'granted' : 'denied'; }
    async requestPermission() { return this.queryPermission(); }
    async isSameEntry(o) { return !!o && o.anbToken === this.anbToken; }
  }
  const handleOf = p => new DesktopHandle(p.token, p.name);

  window.showOpenFilePicker = async (opt = {}) => {
    const p = await invoke('pick_open', { filters: filters(opt.types) });
    if (!p) throw abort();
    return [handleOf(p)];
  };
  window.showSaveFilePicker = async (opt = {}) => {
    const p = await invoke('pick_save', { suggested: String(opt.suggestedName || 'Untitled'), filters: filters(opt.types) });
    if (!p) throw abort();
    return handleOf(p);
  };

  window.ANB_DESKTOP = {
    platform: (navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || '',
    // a stored handle (plain data after IndexedDB) back to a working one
    rehydrate: h => (h && h.anbToken && !(h instanceof DesktopHandle) ? new DesktopHandle(h.anbToken, h.name) : h),
    // exports: browsers download a file; the desktop app asks where to put it
    async download(name, data, type) {
      const ext = (/\.([A-Za-z0-9]{1,8})$/.exec(name) || [])[1];
      let h;
      try { h = await window.showSaveFilePicker({ suggestedName: name, types: ext ? [{ description: ext.toUpperCase() + ' file', accept: { [type || 'application/octet-stream']: ['.' + ext] } }] : [] }); }
      catch (e) { return false; }
      const w = await h.createWritable(); await w.write(data instanceof Blob ? data : new Blob([data], { type })); await w.close();
      return true;
    },
    // files opened by double-click, "Open with", or dropped on the Dock icon
    async takeOpened() { return (await invoke('take_opened')).map(handleOf); },
    onOpened(fn) { if (T.event && T.event.listen) T.event.listen('anb-opened', () => fn()); },
  };
})();
