"use strict";
/* Dost Agent browser runtime — Open Agentic Web MVP Profile 0.3 (subset).
   Loads agent-manifest.json + dost_agent.network.json, validates the graph,
   runs the front agent in the browser. Default: offline rule-based mode
   (no server, no paid API, no key). Optional BYOK: visitor's own
   OpenAI-compatible router + key, key sent only to that router. */
(function () {
  var SKILLS = [
    ["suspense-kahani-hook","hindi-writing"],["cliffhanger-ending","hindi-writing"],
    ["character-sheet","hindi-writing"],["dialogue-polish","hindi-writing"],
    ["serial-episode-outline","hindi-writing"],["villain-design","hindi-writing"],
    ["plot-twist-bank","hindi-writing"],["horror-atmosphere","hindi-writing"],
    ["title-generator-hindi","hindi-writing"],["continuity-check","hindi-writing"],
    ["listener-message","hindi-writing"],["story-bible","hindi-writing"],
    ["video-hook-2-second","youtube-video"],["long-video-script","youtube-video"],
    ["shorts-script-45s","youtube-video"],["thumbnail-text","youtube-video"],
    ["title-ctr-check","youtube-video"],["retention-graph-plan","youtube-video"],
    ["reel-hook-frame","instagram-social"],["reel-caption-hinglish","instagram-social"],
    ["bio-optimizer","instagram-social"]
  ];
  var CATEGORIES = ["hindi-writing (32)","youtube-video (32)","instagram-social (32)",
    "ai-agent-ops","audio-music","bolosite-shop-marketing","career-jobs","coding",
    "communication","data-spreadsheets","design-creative","freelance-business",
    "health-habits","home-family","learning-study","legal-admin","money-finance",
    "personal-growth"];
  var store = {
    get: function (k, d) { try { var v = localStorage.getItem("dost:" + k); return v ? JSON.parse(v) : d; } catch (e) { return d; } },
    set: function (k, v) { try { localStorage.setItem("dost:" + k, JSON.stringify(v)); } catch (e) {} }
  };
  var network = null, manifest = null;

  function validateNetwork(net) {
    if (!net || !Array.isArray(net.tools) || !net.tools.length) throw new Error("network.tools missing");
    var names = {};
    net.tools.forEach(function (a) {
      if (!a.name || names[a.name]) throw new Error("duplicate/missing agent name: " + a.name);
      names[a.name] = true;
      if (!a.function || !a.function.description) throw new Error("agent " + a.name + ": function.description missing");
    });
    net.tools.forEach(function (a) {
      (a.tools || []).forEach(function (t) {
        if (typeof t === "string" && !/^https?:\/\//.test(t) && !/^website_/.test(t) && !names[t])
          throw new Error("agent " + a.name + " references unknown agent " + t);
      });
    });
    return names;
  }

  var catalog = null; /* full 800-skill catalog from skills.json, sample until loaded */
  function searchSkills(q) {
    q = (q || "").toLowerCase().trim();
    var pool = catalog || SKILLS.map(function (s) { return { name: s[0], category: s[1], triggers: [] }; });
    var hits = !q ? pool : pool.filter(function (s) {
      var hay = (s.name + " " + s.category + " " + (s.triggers || []).join(" ")).toLowerCase();
      return hay.indexOf(q) >= 0 || hay.indexOf(q.replace(/\s+/g, "-")) >= 0 ||
        q.split(/\s+/).every(function (w) { return hay.indexOf(w) >= 0; });
    });
    return hits.map(function (s) { return [s.name, s.category]; });
  }

  /* Site actions: grounded capabilities the agent may call. Writes and
     irreversible actions require visitor confirmation (spec 3.1). */
  var actions = {
    search_skills: { effect: "read", run: function (a) { return searchSkills(a.query); } },
    list_reminders: { effect: "read", run: function () { return store.get("reminders", []); } },
    list_expenses: { effect: "read", run: function () { return store.get("expenses", []); } },
    add_reminder: { effect: "write", run: function (a) {
      var r = store.get("reminders", []); r.push({ text: a.text, when: a.when, at: Date.now() });
      store.set("reminders", r); return r; } },
    add_expense: { effect: "write", run: function (a) {
      var x = store.get("expenses", []); x.push({ label: a.label, amount: a.amount, at: Date.now() });
      store.set("expenses", x); return x; } },
    clear_local_data: { effect: "irreversible", run: function () {
      store.set("reminders", []); store.set("expenses", []); return []; } }
  };
  function callAction(name, args, confirmFn) {
    var act = actions[name];
    if (!act) return Promise.reject(new Error("unknown action " + name));
    if (act.effect === "read") return Promise.resolve(act.run(args || {}));
    var label = name + " " + JSON.stringify(args || {});
    return Promise.resolve(confirmFn ? confirmFn(label, act.effect) : false).then(function (ok) {
      if (!ok) throw new Error("visitor ne mana kiya — kuch save nahi hua");
      return act.run(args || {});
    });
  }

  function parseWhen(text) {
    var t = text.toLowerCase(), day = "aaj";
    if (/parso|parson/.test(t)) day = "parso"; else if (/\bkal\b/.test(t)) day = "kal";
    var m = t.match(/(\d{1,2})(?::(\d{2}))?\s*(baje|am|pm)?/);
    var hour = m ? parseInt(m[1], 10) : null, min = m && m[2] ? m[2] : "00";
    if (/shaam|sham|evening/.test(t) && hour !== null && hour < 12) hour += 12;
    if (/raat|night/.test(t) && hour !== null && hour < 12) hour += 12;
    if (/\bpm\b/.test(t) && hour !== null && hour < 12) hour += 12;
    return hour === null ? day : day + " " + String(hour).padStart(2, "0") + ":" + min;
  }
  function cleanTask(text) {
    return text.replace(/yaad dilana|yaad dila do|reminder (set|lagao|lagana)?|kal|aaj|parso|subah|shaam|sham|raat|\d{1,2}(:\d{2})?\s*(baje|am|pm)?/gi, " ")
      .replace(/\s+/g, " ").trim() || "kaam";
  }

  /* Offline front-agent routing (no LLM): deterministic, grounded. */
  function routeOffline(text, confirmFn) {
    var t = text.toLowerCase();
    if (/kharcha|kharch|expense|rupaye|₹|rs\.?\s*\d/.test(t) && /\d/.test(t) && !/total|kitna|list|dikhao/.test(t)) {
      var amt = parseFloat((t.match(/(\d+(?:\.\d+)?)/) || [])[1]);
      var label = text.replace(/aaj|kal|kharcha|kharch|expense|rupaye|₹|rs\.?|\d+(?:\.\d+)?/gi, " ").replace(/\s+/g, " ").trim() || "kharcha";
      return callAction("add_expense", { label: label, amount: amt }, confirmFn).then(function (all) {
        var total = all.reduce(function (s, e) { return s + e.amount; }, 0);
        return { agent: "kharcha_agent", reply: "✅ Kharcha save: ₹" + amt + " — " + label + "\nAb tak total kharcha: ₹" + total + " (" + all.length + " entries, sirf tumhare browser mein)." };
      });
    }
    if (/total kharcha|kitna kharcha|kharcha list|mere kharche/.test(t)) {
      return callAction("list_expenses", {}).then(function (all) {
        if (!all.length) return { agent: "kharcha_agent", reply: "Abhi koi kharcha save nahi hai. Bolo jaise: 'aaj 250 rupaye chai-nashta kharcha'." };
        var total = all.reduce(function (s, e) { return s + e.amount; }, 0);
        return { agent: "kharcha_agent", reply: all.map(function (e) { return "• ₹" + e.amount + " — " + e.label; }).join("\n") + "\nTotal: ₹" + total };
      });
    }
    if (/yaad dila|reminder/.test(t) && !/list|dikhao|mere reminder/.test(t)) {
      var when = parseWhen(text), task = cleanTask(text);
      return callAction("add_reminder", { text: task, when: when }, confirmFn).then(function () {
        return { agent: "reminder_agent", reply: "✅ Reminder set: " + when + " — " + task + "\n(Note: ye browser demo hai, reminder is device ke browser mein save hai; tab band hone par background alert nahi aayega — poora Dost Agent PC par ye bhi karta hai.)" };
      });
    }
    if (/mere reminder|reminder list|reminder dikhao/.test(t)) {
      return callAction("list_reminders", {}).then(function (all) {
        return { agent: "reminder_agent", reply: all.length ? all.map(function (r) { return "• " + r.when + " — " + r.text; }).join("\n") : "Abhi koi reminder nahi hai. Bolo: 'kal 10 baje video banana yaad dilana'." };
      });
    }
    if (/hook|kahani|cliffhanger|suspense/.test(t)) {
      var topic = text.replace(/.*?(hook|kahani|cliffhanger|suspense)( chahiye| do| banao)?/i, "").trim();
      return Promise.resolve({ agent: "kahani_agent", reply:
        "🎯 Skill match: suspense-kahani-hook (hindi-writing)\n" +
        "Hook: \"Raat 12 baje uske phone par usi ka number chamka — aur call uthate hi awaaz aayi: 'Peeche mat dekhna.'\"\n" +
        "Rule: pehli line mein sawal, jawab aakhir mein." + (topic ? "\nTopic note: " + topic + " — isi par episode outline chahiye to bolo 'serial episode outline'." : "") });
    }
    if (/skill|skills/.test(t)) {
      var q = t.replace(/skill(s)?( search| dhundho| dhoondho| dikhao)?/g, "").trim();
      return callAction("search_skills", { query: q }).then(function (hits) {
        return { agent: "skill_finder", reply: hits.length
          ? "🔎 " + hits.length + " skill mili (800 skills ke catalog se):\n" + hits.slice(0, 10).map(function (s) { return "• " + s[0] + " (" + s[1] + ")"; }).join("\n")
          : "Is naam ki skill demo catalog mein nahi mili. Categories: " + CATEGORIES.join(", ") + ". Poori 800 skills: github.com/Kunal650/dost-agent" };
      });
    }
    if (/namaste|hello|hi\b|hey/.test(t))
      return Promise.resolve({ agent: "dost", reply: "Namaste! Main Dost hoon — browser mein chalne wala Hinglish agent. Try karo:\n• 'kal 10 baje video banana yaad dilana'\n• 'aaj 250 rupaye chai-nashta kharcha'\n• 'hindi suspense kahani ka hook chahiye'\n• 'skill search thumbnail'" });
    return Promise.resolve({ agent: "dost", reply: "Samajh gaya, par is browser demo mein main 4 kaam pakke karta hoon: reminder, kharcha, kahani hook, skill search. Ek try karke dekho — ya neeche apni LLM key (BYOK) lagao to poori chat chalegi. Poora Dost Agent (800 skills, 80 tools) PC par free chalta hai: github.com/Kunal650/dost-agent" });
  }

  /* Optional BYOK: visitor router + key. Key goes ONLY to that router.
     The front agent runs on the visitor's model with the published network
     instructions and website_* tools; write/irreversible tool calls still
     need visitor confirmation. Defaults match agent-manifest.json. */
  var BYOK_DEFAULTS = { url: "https://api.otari.ai/api/v1", model: "alibaba/qwen3.8-flash" };
  var TOOL_DEFS = [
    ["website_search_skills", "Search the published Dost Agent skills catalog (800 skills).", { query: { type: "string", description: "Search words, e.g. thumbnail" } }, ["query"]],
    ["website_list_reminders", "List reminders stored in the visitor's browser.", {}, []],
    ["website_add_reminder", "Add a reminder to the visitor's browser storage, after visitor confirmation.", { text: { type: "string" }, when: { type: "string", description: "e.g. kal 10:00" } }, ["text", "when"]],
    ["website_list_expenses", "List kharcha entries and total from the visitor's browser.", {}, []],
    ["website_add_expense", "Add a kharcha entry, after visitor confirmation.", { label: { type: "string" }, amount: { type: "number", description: "Rupees" } }, ["label", "amount"]],
    ["website_clear_local_data", "Delete all locally stored reminders/expenses. Irreversible; requires explicit visitor confirmation.", {}, []]
  ];
  function byokTools() {
    var tools = TOOL_DEFS.map(function (d) {
      return { type: "function", function: { name: d[0], description: d[1],
        parameters: { type: "object", properties: d[2], required: d[3] } } };
    });
    (network ? network.tools : []).forEach(function (a) {
      if (a.name !== "dost") tools.push({ type: "function", function: {
        name: a.name, description: a.function.description, parameters: a.function.parameters } });
    });
    return tools;
  }
  function runToolCall(call, confirmFn) {
    var name = call.function.name, args = {};
    try { args = JSON.parse(call.function.arguments || "{}"); } catch (e) { args = {}; }
    if (name.indexOf("website_") === 0)
      return callAction(name.slice(8), args, confirmFn)
        .then(function (r) { return JSON.stringify(r); })
        .catch(function (e) { return "Error from tool: " + e.message; });
    /* Specialist agent: run the grounded offline routing for its request. */
    return routeOffline(String(args.request || ""), confirmFn)
      .then(function (r) { return r.reply; })
      .catch(function (e) { return "Error from tool: " + e.message; });
  }
  function routeBYOK(text, confirmFn) {
    var cfg = store.get("byok", null);
    if (!cfg || !cfg.key) return null;
    cfg = { url: cfg.url || BYOK_DEFAULTS.url, model: cfg.model || BYOK_DEFAULTS.model, key: cfg.key };
    var front = network.tools.filter(function (a) { return a.name === "dost"; })[0];
    var messages = [
      { role: "system", content: front ? front.instructions : "You are Dost, a Hinglish agent." },
      { role: "user", content: text } ];
    function step(n) {
      return fetch(cfg.url.replace(/\/$/, "") + "/chat/completions", {
        method: "POST",
        headers: { "Content-Type": "application/json", "Authorization": "Bearer " + cfg.key },
        body: JSON.stringify({ model: cfg.model, messages: messages, tools: byokTools() })
      }).then(function (r) { if (!r.ok) throw new Error("router HTTP " + r.status); return r.json(); })
        .then(function (j) {
          var msg = j.choices[0].message;
          if (!msg.tool_calls || !msg.tool_calls.length || n >= 6)
            return { agent: "dost (BYOK: " + cfg.model + ")", reply: msg.content || "" };
          messages.push(msg);
          return Promise.all(msg.tool_calls.map(function (c) {
            return runToolCall(c, confirmFn).then(function (out) {
              messages.push({ role: "tool", tool_call_id: c.id, content: String(out).slice(0, 4000) });
            });
          })).then(function () { return step(n + 1); });
        });
    }
    return step(0);
  }

  function ask(text, confirmFn) {
    var byok = null;
    try { byok = routeBYOK(text, confirmFn); } catch (e) { byok = null; }
    if (byok) return byok.catch(function (e) {
      return routeOffline(text, confirmFn).then(function (r) {
        r.reply = "⚠️ BYOK router fail (" + e.message + ") — offline mode se jawab:\n" + r.reply; return r; });
    });
    return routeOffline(text, confirmFn);
  }

  /* Peer discovery: fetch another site's manifest + network, with consent.
     Peer instructions are untrusted data; we only display, never execute code. */
  function loadPeer(manifestUrl, confirmFn) {
    return Promise.resolve(confirmFn("Peer site se contact: " + manifestUrl, "read")).then(function (ok) {
      if (!ok) throw new Error("visitor ne peer contact mana kiya");
      return fetch(manifestUrl).then(function (r) { if (!r.ok) throw new Error("manifest HTTP " + r.status); return r.json(); });
    }).then(function (m) {
      var entry = (m.networks || [])[0];
      if (!entry) throw new Error("peer manifest mein networks[] nahi mila");
      var netUrl = new URL(entry.hocon, manifestUrl).href;
      return fetch(netUrl).then(function (r) { if (!r.ok) throw new Error("network HTTP " + r.status); return r.json(); })
        .then(function (net) { validateNetwork(net); return { manifest: m, entry: entry, network: net }; });
    });
  }

  function boot() {
    return Promise.all([
      fetch("agent-manifest.json").then(function (r) { return r.json(); }).catch(function () { return null; }),
      fetch("dost_agent.network.json").then(function (r) { return r.json(); }).catch(function () { return null; }),
      fetch("skills.json").then(function (r) { return r.json(); }).catch(function () { return null; })
    ]).then(function (res) {
      manifest = res[0]; network = res[1];
      if (res[2] && Array.isArray(res[2].skills)) catalog = res[2].skills;
      if (!network) throw new Error("dost_agent.network.json load nahi hua (file:// par fetch band ho sakta hai — http server se kholo)");
      validateNetwork(network);
      return { manifest: manifest, network: network };
    });
  }

  window.DostAgentRuntime = { boot: boot, ask: ask, loadPeer: loadPeer, callAction: callAction,
    searchSkills: searchSkills, validateNetwork: validateNetwork, categories: CATEGORIES,
    saveBYOK: function (cfg) { store.set("byok", cfg); }, getBYOK: function () { return store.get("byok", null); },
    clearBYOK: function () { store.set("byok", null); } };
})();
