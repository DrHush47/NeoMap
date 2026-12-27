/* =====================================================================
   NEOMAP DESKTOP BRIDGE (Tauri v2 Native I/O, Dialogs, Window & Drop)
===================================================================== */
(() => {
  'use strict';

  const tauri = typeof window !== 'undefined' ? window.__TAURI__ : null;
  const invoke = tauri?.core?.invoke ? tauri.core.invoke.bind(tauri.core) : null;
  const listen = tauri?.event?.listen ? tauri.event.listen.bind(tauri.event) : null;
  const getCurrentWindow = tauri?.window?.getCurrentWindow
    ? tauri.window.getCurrentWindow.bind(tauri.window)
    : null;

  const isTauri = Boolean(invoke);

  if (isTauri) {
    document.documentElement.classList.add('is-desktop');
  }

  function parentDirOf(filePath) {
    if (!filePath || typeof filePath !== 'string') return null;
    const normalized = filePath.replace(/[\\/]+$/, '');
    const idx = Math.max(normalized.lastIndexOf('\\'), normalized.lastIndexOf('/'));
    if (idx <= 0) return null;
    return normalized.slice(0, idx);
  }

  function normalizePathKey(filePath) {
    if (!filePath || typeof filePath !== 'string') return '';
    return filePath.replace(/\\/g, '/').toLowerCase();
  }

  function makeNativeHandle(path, name) {
    const cleanName = name || (path ? path.split(/[\\/]/).pop() : '');
    return {
      __native: true,
      path,
      name: cleanName
    };
  }

  function isNativeHandle(handle) {
    return Boolean(handle && handle.__native && typeof handle.path === 'string' && handle.path.length > 0);
  }

  function initNativeWindowChrome() {
    if (!isTauri || !getCurrentWindow) return;
    const win = getCurrentWindow();

    const btnMin = document.getElementById('btn-win-min');
    const btnMax = document.getElementById('btn-win-max');
    const btnClose = document.getElementById('btn-win-close');

    const syncMaxState = async () => {
      if (!btnMax) return;
      try {
        const maximized = await win.isMaximized();
        btnMax.classList.toggle('is-maximized', maximized);
        btnMax.title = maximized ? 'Восстановить' : 'Развернуть';
        document.documentElement.classList.toggle('is-maximized', maximized);
      } catch (_) {}
    };

    if (btnMin) {
      btnMin.addEventListener('click', (e) => {
        e.stopPropagation();
        void win.minimize();
      });
    }

    if (btnMax) {
      btnMax.addEventListener('click', async (e) => {
        e.stopPropagation();
        try {
          await win.toggleMaximize();
          await syncMaxState();
        } catch (_) {}
      });
    }

    if (btnClose) {
      btnClose.addEventListener('click', (e) => {
        e.stopPropagation();
        void win.close();
      });
    }

    // Keep maximize/restore icon synced when snapped via Aero Snap or Win+Up
    let maximizeCheckPending = false;
    window.addEventListener('resize', () => {
      if (maximizeCheckPending) return;
      maximizeCheckPending = true;
      requestAnimationFrame(async () => {
        try { await syncMaxState(); } finally { maximizeCheckPending = false; }
      });
    });
    void syncMaxState();

    // Suppress default browser context menu on UI chrome (keep normal Copy/Paste in inputs)
    document.addEventListener('contextmenu', (e) => {
      if (e.target && e.target.closest('input, textarea, [contenteditable="true"]')) return;
      e.preventDefault();
    });

    // Suppress native browser reload/print/devtools-print shortcuts so app feels 100% desktop-native
    window.addEventListener('keydown', (e) => {
      const mod = e.ctrlKey || e.metaKey;
      if (e.key === 'F5' || (mod && (e.code === 'KeyR' || e.code === 'KeyP'))) {
        e.preventDefault();
      }
    }, true);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initNativeWindowChrome, { once: true });
  } else {
    initNativeWindowChrome();
  }

  window.NeoMapDesktop = {
    isTauri,
    parentDirOf,
    normalizePathKey,
    makeNativeHandle,
    isNativeHandle,

    async getStartupFile() {
      if (!isTauri) return null;
      return invoke('get_startup_file');
    },

    async readTextFile(path) {
      if (!isTauri) throw new Error('Desktop API unavailable');
      try {
        return await invoke('read_text_file', { path });
      } catch (err) {
        const msg = String(err || '');
        if (msg === 'NOT_FOUND' || msg.includes('NOT_FOUND')) {
          const e = new Error('Файл не найден на диске');
          e.name = 'NotFoundError';
          throw e;
        }
        throw new Error(msg || 'Не удалось прочитать файл');
      }
    },

    async writeTextFile(path, content) {
      if (!isTauri) throw new Error('Desktop API unavailable');
      return invoke('write_text_file', { path, content });
    },

    async statFile(path) {
      if (!isTauri) return { exists: false, mtimeMs: 0 };
      return invoke('stat_file', { path });
    },

    async loadDesktopMeta() {
      if (!isTauri) return { activeFilePath: null, lastDir: null, recentFiles: [] };
      try {
        return await invoke('load_desktop_meta');
      } catch (_) {
        return { activeFilePath: null, lastDir: null, recentFiles: [] };
      }
    },

    async saveDesktopMeta(meta) {
      if (!isTauri) return;
      try {
        await invoke('save_desktop_meta', { meta });
      } catch (err) {
        console.warn('NeoMap could not save desktop meta:', err);
      }
    },

    async openFileDialog(defaultDir = null) {
      if (!isTauri) return null;
      return invoke('open_file_dialog', { defaultDir });
    },

    async saveFileDialog({ suggestedName = null, defaultDir = null, preferXml = false } = {}) {
      if (!isTauri) return null;
      return invoke('save_file_dialog', { suggestedName, defaultDir, preferXml });
    },

    async exportXmlDialog({ suggestedName = null, defaultDir = null, content = '' } = {}) {
      if (!isTauri) return null;
      return invoke('export_xml_dialog', { suggestedName, defaultDir, content });
    },

    async setWindowTitle(title) {
      if (!isTauri) {
        document.title = title;
        return;
      }
      document.title = title;
      try {
        await invoke('set_window_title', { title });
      } catch (_) {}
    },

    async revealInExplorer(path) {
      if (!isTauri || !path) return;
      return invoke('reveal_in_explorer', { path });
    },

    onDragDrop({ onEnter, onLeave, onDrop } = {}) {
      if (!isTauri || !listen) return;
      listen('tauri://drag-enter', () => {
        if (onEnter) onEnter();
      });
      listen('tauri://drag-leave', () => {
        if (onLeave) onLeave();
      });
      listen('tauri://drag-drop', (event) => {
        if (onLeave) onLeave();
        const paths = event?.payload?.paths;
        if (Array.isArray(paths) && paths.length > 0 && onDrop) {
          onDrop(paths);
        }
      });
    },

    async onCloseRequested(handler) {
      if (!isTauri || !getCurrentWindow) return;
      try {
        const win = getCurrentWindow();
        await win.onCloseRequested(async (event) => {
          event.preventDefault();
          const allowClose = await handler();
          if (allowClose) {
            await win.destroy();
          }
        });
      } catch (err) {
        console.warn('NeoMap could not register close guard:', err);
      }
    }
  };
})();
