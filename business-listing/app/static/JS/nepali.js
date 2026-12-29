/* Puts text that JavaScript writes (messages, charts, answers of the server) into Nepali. Only loaded in Nepali.
   It follows the rules of app/models/services/page_translator.py and uses the same list of words. */
(async function () {
  "use strict";
  const words = await (await fetch(document.currentScript.dataset.words)).json();
  const MONTHS = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec";
  const VALUE = new RegExp(`\\d{1,2} (?:${MONTHS})\\b(?: \\d{4})?|(?:${MONTHS}) \\d{4}|(?:Rs )?\\d+(?:[.,:]\\d+)*(?: (?:L|Cr)\\b)?`, "g");

  const LABELS = ["placeholder", "title", "aria-label", "alt"];

  function translate(english) {
    const key = english.trim().replace(/\s+/g, " ");
    if (!key || !/[A-Za-z]/.test(key)) return english;
    const values = key.match(VALUE) || [];
    const pattern = key.replace(VALUE, "#");
    let nepali = words[key] || words[pattern] || (/[A-Za-z]/.test(pattern) ? null : pattern);
    if (typeof nepali !== "string") return english;
    values.forEach((value) => {
      nepali = nepali.replace("#", () => value.replace(/[A-Za-z]+/g, (unit) => words["@units"][unit] || unit));
    });
    return english.match(/^\s*/)[0] + nepali + english.match(/\s*$/)[0];
  }

  function visitLabel(element, name) {
    const label = element.getAttribute(name);
    const text = label && translate(label);
    if (text !== label) element.setAttribute(name, text);  // only a real change, or the observer would never stop
  }

  function visit(node) {
    if (node.nodeType === Node.TEXT_NODE) {
      if (!node.parentElement || node.parentElement.closest("[translate=no], script, style, textarea")) return;
      const text = translate(node.data);
      if (text !== node.data) node.data = text;
    } else if (node.nodeType === Node.ELEMENT_NODE) {
      if (node.closest("[translate=no]")) return;
      LABELS.forEach((name) => visitLabel(node, name));
      node.childNodes.forEach(visit);
    }
  }

  window.toNepali = translate;
  visit(document.body);
  new MutationObserver((changes) => changes.forEach((change) => {
    if (change.type === "characterData") visit(change.target);
    else if (change.type === "attributes") visitLabel(change.target, change.attributeName);
    else change.addedNodes.forEach(visit);
  })).observe(document.body, { childList: true, subtree: true, characterData: true, attributeFilter: LABELS });

  const ask = window.confirm.bind(window);
  window.confirm = (question) => ask(translate(question));
})();
