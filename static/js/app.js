(function () {
  function copyText(text) {
    if (!text) return;

    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).catch(function () {
        fallbackCopy(text);
      });
      return;
    }

    fallbackCopy(text);
  }

  function fallbackCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "absolute";
    ta.style.left = "-9999px";
    document.body.appendChild(ta);
    ta.select();
    try {
      document.execCommand("copy");
    } catch (e) {
      // ignore
    }
    document.body.removeChild(ta);
  }

  document.addEventListener("click", function (ev) {
    var btn = ev.target.closest("[data-copy-target]");
    if (!btn) return;

    var sel = btn.getAttribute("data-copy-target");
    if (!sel) return;

    var el = document.querySelector(sel);
    if (!el) return;

    var text = (el.innerText || "").trim();
    copyText(text);

    btn.classList.add("dt-copied");
    var prev = btn.innerText;
    btn.innerText = "Copied";
    setTimeout(function () {
      btn.innerText = prev;
      btn.classList.remove("dt-copied");
    }, 900);
  });
})();
