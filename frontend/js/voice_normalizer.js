// AURA voice normalizer: maps misheard speech to the exact commands the backend understands.
(function () {
  if (window.__auraNormalizer) return;
  window.__auraNormalizer = true;
  var origFetch = window.fetch.bind(window);

  var LEAVE_ALONE = /\b(start|stop|halt|pause|camera|open|dashboard|home|communication|sign|mode|reset)\b/;

  var RULES = [
    [/\b(help|commands?|what can (i|you)|options)\b/, "help"],
    [/\b(repeat|again|say that|once more|come again|what did you say|pardon)\b/, "repeat"],
    [/\b(status|state|are you (on|running|working)|how are you)\b/, "status"],
    [/\b(approach\w*|coming|incoming|moving towards?|moving toward)\b/, "what is approaching"],
    [/\b(ahead|a head|the head|ahed|in front|infront|front of me|straight|forward)\b/, "what is ahead"],
    [/\b(left|lift|laughed|leftside)\b/, "what is on my left"],
    [/\b(right|write|rite|white)\b/, "what is on my right"],
    [/\b(nearby|near by|near me|objects?|things)\b/, "what objects are nearby"],
    [/\b(describe|surroundings?|surrounding|scene|around|see|looking|what is here|whats here)\b/, "describe surroundings"]
  ];

  function normalize(text) {
    var t = String(text || "").toLowerCase().replace(/[^a-z' ]/g, " ").replace(/\s+/g, " ").trim();
    if (!t) return text;
    if (LEAVE_ALONE.test(t)) return text;
    for (var i = 0; i < RULES.length; i++) {
      if (RULES[i][0].test(t)) return RULES[i][1];
    }
    return text;
  }

  window.fetch = function (input, init) {
    try {
      var url = typeof input === "string" ? input : ((input && input.url) || "");
      if (url.indexOf("/api/aura/voice/command") !== -1 && init && typeof init.body === "string") {
        var obj = JSON.parse(init.body);
        var changed = false;
        Object.keys(obj).forEach(function (k) {
          if (typeof obj[k] === "string" && /command|text|transcript|query|phrase|speech|utterance/i.test(k)) {
            var n = normalize(obj[k]);
            if (n !== obj[k]) {
              console.log("[AURA normalizer]", JSON.stringify(obj[k]), "->", JSON.stringify(n));
              obj[k] = n;
              changed = true;
            }
          }
        });
        if (changed) {
          init = Object.assign({}, init, { body: JSON.stringify(obj) });
        }
      }
    } catch (e) { /* never break the page */ }
    return origFetch(input, init);
  };
})();
