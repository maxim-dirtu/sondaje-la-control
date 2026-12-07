// sharing.md §5: a comparison URL typed or edited by hand (wrong order, duplicates, upper case)
// is put in canonical form and opened; any other unknown path stays on this 404 page.
// The page lists the pollster IDs that have a card; the script makes no request.
(function () {
  "use strict";
  var el = document.getElementById("comparatie-ids");
  if (!el) {
    return;
  }
  var prefix = el.getAttribute("data-compare");
  var path = window.location.pathname.toLowerCase();
  if (!prefix || path.indexOf(prefix) !== 0) {
    return;
  }
  var known = (el.getAttribute("data-pollsters") || "").split(" ");
  var seen = {};
  var ids = path.slice(prefix.length).split("/").filter(function (id) {
    if (!id || seen[id]) {
      return false;
    }
    seen[id] = true;
    return true;
  });
  if (ids.length < 2 || ids.length > 4) {
    return;
  }
  for (var i = 0; i < ids.length; i += 1) {
    if (known.indexOf(ids[i]) < 0) {
      return;
    }
  }
  ids.sort();
  var target = prefix + ids.join("/") + "/";
  if (target !== window.location.pathname) {
    window.location.replace(target);
  }
})();
