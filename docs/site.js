/*
 * Behavior of the documentation site. docs/build.py makes the pages.
 *
 * Without JavaScript, each page is complete: all sections are open, and the
 * list of pages is open.
 *
 * With JavaScript:
 * - Each section heading becomes a button that opens and closes the section
 *   (the WAI-ARIA accordion pattern). At the start, only the first sections
 *   are open (data-open="true"). A button above the sections opens or closes
 *   all of them.
 * - A link to a heading or to a part of a closed section opens that section.
 *   In Chrome and Edge, the find command of the browser also finds text in a
 *   closed section, and opens it (hidden="until-found").
 * - On the overview page, the sections in one card become tabs (the WAI-ARIA
 *   tabs pattern). The arrow keys, Home and End move between the tabs.
 * - A printed page shows all sections and all tabs.
 * - On a narrow screen, the list of pages is closed at the start.
 * - A table that is wider than its card can scroll. Then it is focusable, so
 *   that a keyboard user can scroll it too.
 */
(function () {
  "use strict";

  var CHEVRON =
    '<svg class="chev" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false">' +
    '<path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  var untilFound = "onbeforematch" in document.body;
  var sections = [];
  var toggleAll = document.querySelector(".js-toggle-all");

  function isOpen(s) {
    return s.button.getAttribute("aria-expanded") === "true";
  }

  function setOpen(s, open) {
    s.button.setAttribute("aria-expanded", open ? "true" : "false");
    if (open) {
      s.body.removeAttribute("hidden");
      markTables(s.body);
    } else {
      s.body.setAttribute("hidden", untilFound ? "until-found" : "");
    }
  }

  function updateToggleAll() {
    if (toggleAll) {
      toggleAll.textContent = sections.every(isOpen) ? "Close all sections" : "Open all sections";
    }
  }

  function tableLabel(wrap) {
    var heads = wrap.querySelectorAll("thead th");
    var names = [];
    for (var i = 0; i < heads.length && i < 4; i++) {
      names.push(heads[i].textContent.trim());
    }
    return "Table: " + names.join(", ");
  }

  function markTables(root) {
    var wraps = (root || document).querySelectorAll(".table-wrap");
    for (var i = 0; i < wraps.length; i++) {
      var w = wraps[i];
      if (w.scrollWidth > w.clientWidth + 1) {
        if (!w.hasAttribute("tabindex")) {
          w.setAttribute("tabindex", "0");
          w.setAttribute("role", "region");
          w.setAttribute("aria-label", tableLabel(w));
        }
      } else if (w.hasAttribute("tabindex")) {
        w.removeAttribute("tabindex");
        w.removeAttribute("role");
        w.removeAttribute("aria-label");
      }
    }
  }

  Array.prototype.forEach.call(document.querySelectorAll(".section"), function (el) {
    var heading = el.querySelector(".section-title");
    var body = el.querySelector(".section-body");
    if (!heading || !body) {
      return;
    }
    var button = document.createElement("button");
    button.type = "button";
    button.className = "section-toggle";
    button.setAttribute("aria-controls", body.id);
    var label = document.createElement("span");
    while (heading.firstChild) {
      label.appendChild(heading.firstChild);
    }
    button.appendChild(label);
    button.insertAdjacentHTML("beforeend", CHEVRON);
    heading.appendChild(button);
    el.classList.add("is-enhanced");

    var s = { el: el, button: button, body: body };
    sections.push(s);
    button.addEventListener("click", function () {
      setOpen(s, !isOpen(s));
      updateToggleAll();
    });
    body.addEventListener("beforematch", function () {
      setOpen(s, true);
      updateToggleAll();
    });
    setOpen(s, el.getAttribute("data-open") === "true");
  });

  if (toggleAll && sections.length > 1) {
    toggleAll.hidden = false;
    toggleAll.addEventListener("click", function () {
      var open = !sections.every(isOpen);
      sections.forEach(function (s) {
        setOpen(s, open);
      });
      updateToggleAll();
    });
    updateToggleAll();
  }

  // Tabs on the overview page (the WAI-ARIA tabs pattern, with automatic activation).
  var tabsets = [];

  function selectTab(set, index, focus) {
    set.tabs.forEach(function (tab, i) {
      var on = i === index;
      tab.setAttribute("aria-selected", on ? "true" : "false");
      tab.tabIndex = on ? 0 : -1;
      if (on) {
        set.panels[i].removeAttribute("hidden");
      } else {
        set.panels[i].setAttribute("hidden", untilFound ? "until-found" : "");
      }
    });
    if (focus) {
      set.tabs[index].focus();
    }
    markTables(set.panels[index]);
  }

  Array.prototype.forEach.call(document.querySelectorAll(".tabs"), function (box) {
    var panels = Array.prototype.slice.call(box.querySelectorAll(".tab-panel"));
    if (panels.length < 2) {
      return;
    }
    var list = document.createElement("div");
    list.className = "tab-list";
    list.setAttribute("role", "tablist");
    list.setAttribute("aria-label", box.getAttribute("data-label") || "Sections");
    var set = { panels: panels, tabs: [] };
    panels.forEach(function (panel, i) {
      var heading = panel.querySelector("h2");
      var tab = document.createElement("button");
      tab.type = "button";
      tab.className = "tab";
      tab.id = panel.id + "-tab";
      tab.setAttribute("role", "tab");
      tab.setAttribute("aria-controls", panel.id);
      tab.textContent = heading ? heading.textContent : "Section " + (i + 1);
      panel.setAttribute("role", "tabpanel");
      panel.setAttribute("aria-labelledby", tab.id);
      panel.setAttribute("tabindex", "0");
      tab.addEventListener("click", function () {
        selectTab(set, i, false);
      });
      tab.addEventListener("keydown", function (e) {
        var next = null;
        if (e.key === "ArrowRight") {
          next = (i + 1) % panels.length;
        } else if (e.key === "ArrowLeft") {
          next = (i - 1 + panels.length) % panels.length;
        } else if (e.key === "Home") {
          next = 0;
        } else if (e.key === "End") {
          next = panels.length - 1;
        }
        if (next !== null) {
          e.preventDefault();
          selectTab(set, next, true);
        }
      });
      panel.addEventListener("beforematch", function () {
        selectTab(set, i, false);
      });
      list.appendChild(tab);
      set.tabs.push(tab);
    });
    box.insertBefore(list, box.firstChild);
    box.classList.add("is-enhanced");
    tabsets.push(set);
    selectTab(set, 0, false);
  });

  function showTarget() {
    var id;
    try {
      id = decodeURIComponent(location.hash.slice(1));
    } catch (e) {
      return;
    }
    var target = id && document.getElementById(id);
    if (!target) {
      return;
    }
    for (var i = 0; i < sections.length; i++) {
      if (sections[i].el.contains(target) && !isOpen(sections[i])) {
        setOpen(sections[i], true);
        updateToggleAll();
      }
    }
    tabsets.forEach(function (set) {
      set.panels.forEach(function (panel, n) {
        if (panel.contains(target) && panel.hasAttribute("hidden")) {
          selectTab(set, n, false);
        }
      });
    });
    target.scrollIntoView();
  }

  window.addEventListener("hashchange", showTarget);
  if (location.hash) {
    showTarget();
  }

  var before = [];
  window.addEventListener("beforeprint", function () {
    before = sections.map(isOpen);
    sections.forEach(function (s) {
      setOpen(s, true);
    });
  });
  window.addEventListener("afterprint", function () {
    sections.forEach(function (s, i) {
      setOpen(s, before[i]);
    });
    updateToggleAll();
  });

  var nav = document.querySelector(".sidenav-box");
  if (nav && window.matchMedia) {
    var wide = window.matchMedia("(min-width: 64em)");
    nav.open = wide.matches;
    var follow = function () {
      if (wide.matches) {
        nav.open = true;
      }
    };
    if (wide.addEventListener) {
      wide.addEventListener("change", follow);
    } else if (wide.addListener) {
      wide.addListener(follow);
    }
  }

  markTables(document);
  var timer;
  window.addEventListener("resize", function () {
    clearTimeout(timer);
    timer = setTimeout(function () {
      markTables(document);
    }, 150);
  });
})();
