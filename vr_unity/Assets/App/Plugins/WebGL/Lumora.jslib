// Thin bridge to lumora.js, which the page loads. Browsers do sound and the microphone their own way.
mergeInto(LibraryManager.library, {
  $LumoraText: function (s) {
    var n = lengthBytesUTF8(s) + 1, p = _malloc(n);
    stringToUTF8(s, p, n);
    return p;
  },
  LumoraApi__deps: ['$LumoraText'],
  LumoraApi: function () { return LumoraText(window.Lumora.api()); },
  LumoraVisitor__deps: ['$LumoraText'],
  LumoraVisitor: function () { return LumoraText(window.Lumora.visitor()); },
  LumoraEntered: function () { return window.Lumora.entered ? 1 : 0; },
  LumoraStep: function (s) { window.Lumora.step(UTF8ToString(s)); },
  LumoraSubtitle: function (s) { window.Lumora.subtitle(UTF8ToString(s)); },
  LumoraMicAsk: function () { window.Lumora.mic.ask(); },
  LumoraMicState: function () { return window.Lumora.mic.state; },
  LumoraMicOpen: function () { window.Lumora.mic.open(); },
  LumoraMicRead: function (p, n) { return window.Lumora.mic.read(HEAPF32.subarray(p >> 2, (p >> 2) + n)) ? 1 : 0; },
  LumoraMicClose: function () { window.Lumora.mic.close(); },
  LumoraDecode: function (p, n) { return window.Lumora.decode(HEAPU8.slice(p, p + n).buffer); },
  LumoraDecoded: function (id) { return window.Lumora.decoded(id); },
  LumoraDecodedRate: function (id) { return window.Lumora.clips[id].sampleRate; },
  LumoraDecodedCopy: function (id, p, n) { window.Lumora.copy(id, HEAPF32.subarray(p >> 2, (p >> 2) + n)); },
  LumoraSound: function (p) { window.Lumora.sound(HEAPF32.slice(p >> 2, (p >> 2) + 8)); },
  LumoraNote: function (pitch, age, level, bend, bird) { window.Lumora.note([pitch, age, level, bend, bird]); }
});
