/**
 * Shared utilities for all pages.
 * Each page imports this then adds its own logic.
 */

/** Make an API call and return { status, data }. */
async function apiCall(method, path, body) {
  const opts = {
    method,
    headers: { Accept: "application/json" },
  };
  if (body !== undefined && body !== null) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  try {
    const res = await fetch(path, opts);
    const text = await res.text();
    let data = null;
    try { data = JSON.parse(text); } catch (_) {}
    return { status: res.status, data };
  } catch (err) {
    return { status: 0, data: null };
  }
}

/** Show a notice in the shared notice area. */
function showNotice(type, title, body, detail, actionLabel, actionFn) {
  const area = document.getElementById("notice-area");
  const cls  = type === "success" ? "success" : "error";
  const role = type === "success" ? "status" : "alert";

  let actionHtml = "";
  if (actionLabel) {
    actionHtml = `<div class="notice-action">
      <button class="btn btn-primary" id="notice-action-btn">${actionLabel}</button>
    </div>`;
  }

  area.innerHTML = `
    <div class="notice ${cls}" role="${role}" aria-live="${type === "success" ? "polite" : "assertive"}">
      <div class="notice-title">${escHtml(title)}</div>
      <div class="notice-body">${escHtml(body)}</div>
      ${detail ? `<div class="notice-detail">${escHtml(detail)}</div>` : ""}
      ${actionHtml}
    </div>`;

  if (actionLabel && actionFn) {
    document.getElementById("notice-action-btn").addEventListener("click", actionFn);
  }
}

function clearNotice() {
  document.getElementById("notice-area").innerHTML = "";
}

function escHtml(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

/** Mark an area as busy while a promise runs. */
function withBusy(el, fn) {
  el.setAttribute("aria-busy", "true");
  return Promise.resolve(fn()).finally(() => el.removeAttribute("aria-busy"));
}

/** Disable / enable multiple elements. */
function setDisabled(elements, disabled) {
  for (const el of elements) {
    if (el) el.disabled = disabled;
  }
}
