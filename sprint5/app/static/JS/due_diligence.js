/* due_diligence.js: the live checklist page. Every form also works without JavaScript. */
(function () {
  "use strict";
  var root = document.getElementById("dd");
  if (!root) return;
  root.classList.add("js");

  var csrf = root.dataset.csrf;
  var STATUS_KEYS = { "Pending": "pending", "In Progress": "in_progress", "Completed": "completed", "Not Applicable": "na" };
  var filter = root.dataset.active || "all";

  /* ---------- messages ---------- */
  function toast(message, kind) {
    var box = document.querySelector(".toasts");
    if (!box) { box = document.createElement("div"); box.className = "toasts"; box.setAttribute("aria-live", "polite"); document.body.append(box); }
    var item = document.createElement("div");
    item.className = "toast toast--" + (kind || "success");
    item.textContent = message;                          // textContent: never HTML
    box.append(item);
    setTimeout(function () { item.remove(); }, 3500);
  }

  /* ---------- talk to the server ---------- */
  async function send(url, form) {
    var body = new FormData(form);
    try {
      var response = await fetch(url, {
        method: "POST", body: body, credentials: "same-origin",
        headers: { "X-Requested-With": "fetch", "X-CSRF-Token": csrf, "Accept": "application/json" }
      });
      if (!(response.headers.get("content-type") || "").includes("application/json")) { window.location.reload(); return null; }   // logged out: the server sends the login page
      return { ok: response.ok, data: await response.json() };
    } catch (error) {
      toast("Network problem. Check your connection and try again.", "error");
      return null;
    }
  }

  /* ---------- progress numbers ---------- */
  function applySummary(summary) {
    root.querySelector("[data-overall-percent]").textContent = summary.percent;
    root.querySelector("[data-overall-done]").textContent = summary.completed;
    root.querySelector("[data-overall-counted]").textContent = summary.counted;
    var overall = document.getElementById("dd-overall");
    overall.firstElementChild.style.width = summary.percent + "%";
    overall.setAttribute("aria-valuenow", summary.percent);
    root.querySelector('[data-count-for="all"]').textContent = summary.total;
    Object.keys(STATUS_KEYS).forEach(function (status) {
      root.querySelector('[data-count-for="' + status + '"]').textContent = summary[STATUS_KEYS[status]];
    });
    root.querySelectorAll(".dd-cat").forEach(function (category) {
      var numbers = summary.categories[category.dataset.category];
      if (!numbers) return;
      category.querySelector("[data-cat-count]").textContent = numbers.completed + "/" + numbers.counted;
      category.querySelector("[data-cat-bar]").style.width = numbers.percent + "%";
    });
    var done = summary.counted > 0 && summary.completed === summary.counted;
    var pill = document.getElementById("dd-status");
    pill.textContent = done ? "Completed" : "In Progress";
    pill.classList.toggle("status-pill--done", done);
  }

  /* ---------- filter tabs ---------- */
  function applyFilter() {
    var visibleAnywhere = 0;
    root.querySelectorAll(".dd-cat").forEach(function (category) {
      var visible = 0;
      category.querySelectorAll(".dd-item").forEach(function (item) {
        var show = filter === "all" || item.dataset.status === filter;
        item.hidden = !show;
        if (show) visible++;
      });
      category.hidden = visible === 0;
      visibleAnywhere += visible;
    });
    document.getElementById("dd-empty").hidden = visibleAnywhere !== 0;
    root.querySelectorAll(".dd-tab").forEach(function (tab) { tab.setAttribute("aria-pressed", String(tab.dataset.filter === filter)); });
    var url = new URL(window.location.href);
    if (filter === "all") url.searchParams.delete("status"); else url.searchParams.set("status", filter);
    history.replaceState(null, "", url);
  }
  root.querySelectorAll(".dd-tab").forEach(function (tab) {
    tab.addEventListener("click", function () { filter = tab.dataset.filter; applyFilter(); });
  });
  applyFilter();

  /* ---------- change the status of a task ---------- */
  root.addEventListener("change", async function (event) {
    var select = event.target.closest(".dd-select");
    if (!select) return;
    var previous = select.dataset.status;
    var request = send(select.form.action, select.form);      // reads the form now, before the menu is disabled
    select.disabled = true;
    var result = await request;
    select.disabled = false;
    if (result && result.ok) {
      select.dataset.status = select.value;
      select.closest(".dd-item").dataset.status = select.value;
      applySummary(result.data.summary);
      applyFilter();
      toast(result.data.message);
    } else {
      select.value = previous;
      if (result) toast(result.data.error || "Could not save the change.", "error");
    }
  });

  /* ---------- add your own task ---------- */
  root.addEventListener("submit", async function (event) {
    var form = event.target.closest(".dd-add-form");
    if (!form) return;
    event.preventDefault();
    var button = form.querySelector("button[type=submit]");
    button.disabled = true;
    var result = await send(form.action, form);
    button.disabled = false;
    if (result && result.ok) {
      var holder = document.createElement("template");
      holder.innerHTML = result.data.html.trim();
      form.closest(".dd-cat").querySelector(".dd-list").append(holder.content.firstElementChild);
      applySummary(result.data.summary);
      applyFilter();
      form.reset();
      form.closest(".dd-add").open = false;
      toast(result.data.message);
    } else if (result) {
      toast(result.data.error || "Could not add the task.", "error");
    }
  });

  /* ---------- edit and delete your own tasks ---------- */
  var dialog = document.getElementById("edit-dialog");
  var editForm = document.getElementById("edit-form");
  var editing = null;

  root.addEventListener("click", async function (event) {
    var edit = event.target.closest("[data-edit]");
    var del = event.target.closest("[data-delete]");
    if (edit) {
      editing = edit.closest(".dd-item");
      editForm.action = edit.dataset.url;
      editForm.elements.title.value = editing.querySelector(".dd-item__title").textContent;
      editForm.elements.description.value = editing.querySelector(".dd-item__desc").textContent;
      document.getElementById("edit-error").textContent = "";
      dialog.showModal();
    }
    if (del && window.confirm("Delete this task?")) {
      var item = del.closest(".dd-item");
      var result = await send(del.dataset.url, editForm);          // the delete needs no fields: any form carries the token
      if (result && result.ok) {
        item.remove();
        applySummary(result.data.summary);
        applyFilter();
        toast(result.data.message);
      } else if (result) {
        toast(result.data.error || "Could not delete the task.", "error");
      }
    }
  });

  if (dialog) {
    document.getElementById("edit-cancel").addEventListener("click", function () { dialog.close(); });
    editForm.addEventListener("submit", async function (event) {
      event.preventDefault();
      var result = await send(editForm.action, editForm);
      if (result && result.ok) {
        editing.querySelector(".dd-item__title").textContent = result.data.item.title;
        editing.querySelector(".dd-item__desc").textContent = result.data.item.description;
        dialog.close();
        toast(result.data.message);
      } else if (result) {
        document.getElementById("edit-error").textContent = result.data.error || "Could not save the task.";
      }
    });
  }

  /* ---------- confirm before deleting the whole checklist ---------- */
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) { if (!window.confirm(form.dataset.confirm)) event.preventDefault(); });
  });
})();
