// "+ Tilføj" and "Fjern" for the repeatable sections of the agent form
// (the repeat macro in templates/_sections.html).
//
// "+ Tilføj" copies the section's blank <template> row and replaces the
// placeholder row number (data-new-row) with the next free number, so the new
// inputs get names like member-3. "Fjern" removes a row from the page; it is
// not posted, so when the form is saved, that value (or stored relation) is
// gone. Numbers are never reused, and the server reads whatever numbers are
// posted, so gaps after a removed row do not matter.
//
// Without this script the buttons stay hidden and the form still works with
// the rows the server rendered.
(function () {
  "use strict";

  function showButtons(scope) {
    scope.querySelectorAll("[data-remove-row]").forEach(function (button) {
      button.hidden = false;
    });
  }

  document.querySelectorAll("[data-repeat]").forEach(function (section) {
    var rows = section.querySelector("[data-rows]");
    var template = section.querySelector("template");
    var add = section.querySelector("[data-add-row]");
    var placeholder = section.getAttribute("data-new-row");
    var next = Number(add.getAttribute("data-next-row"));

    add.hidden = false;
    showButtons(rows);

    add.addEventListener("click", function () {
      var html = template.innerHTML.split(placeholder).join(String(next));
      next += 1;
      rows.insertAdjacentHTML("beforeend", html);
      var row = rows.lastElementChild;
      showButtons(row);
      var field = row.querySelector("input:not([type=hidden]), select, textarea");
      if (field) { field.focus(); }
    });

    rows.addEventListener("click", function (event) {
      var button = event.target.closest("[data-remove-row]");
      if (!button) { return; }
      button.closest("[data-row]").remove();
      add.focus();
    });
  });
})();
