// The game's side of the web page. C# calls these through Core/Web.cs.
mergeInto(LibraryManager.library, {
  // localStorage writes finish before the call returns, so a save survives closing the tab a moment later.
  // Unity's own files (IndexedDB) are written later, and every Unity game on this address shares them.
  CloudrootStore: function (key, value) {
    try { localStorage.setItem('cloudroot.' + UTF8ToString(key), UTF8ToString(value)); return 1; }
    catch (e) { return 0; } // storage is blocked or full
  },
  CloudrootLoad__deps: ['$stringToNewUTF8'],
  CloudrootLoad: function (key) {
    var v = null;
    try { v = localStorage.getItem('cloudroot.' + UTF8ToString(key)); } catch (e) { }
    return stringToNewUTF8(v === null ? '' : v); // Unity frees the copy
  },
  CloudrootRemove: function (key) {
    try { localStorage.removeItem('cloudroot.' + UTF8ToString(key)); } catch (e) { }
  },
  CloudrootTouchFirst: function () { return matchMedia('(pointer: coarse)').matches ? 1 : 0; },
  CloudrootCanFullscreen: function () { return document.fullscreenEnabled ? 1 : 0; }, // not on iPhone
  CloudrootIsFullscreen: function () { return document.fullscreenElement ? 1 : 0; },
  CloudrootFullscreen: function (on) {
    if (!on) { if (document.fullscreenElement) document.exitFullscreen(); return; }
    // the whole page, so its own notices still show; phones that can also turn sideways
    document.documentElement.requestFullscreen({ navigationUI: 'hide' }).then(function () {
      if (matchMedia('(pointer: coarse)').matches && screen.orientation && screen.orientation.lock)
        return screen.orientation.lock('landscape');
    }).catch(function () { });
  }
});
