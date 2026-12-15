// Web addresses in ticket text become links (issue #56). Only http and https: any other
// scheme, javascript: and data: included, stays plain text.

export type Part = { text: string; href?: string };

// No nested or overlapping quantifiers, so matching stays linear on any input.
const ADDRESS = /https?:\/\/[^\s<>"']+/gi;
const TRAILING = /[.,;:!?'"]$/;
const SKIP = new Set(["A", "CODE", "PRE"]);

/** The address in `raw` without the punctuation that ends the sentence around it. */
function trim(raw: string): string {
  let url = raw;
  for (;;) {
    if (TRAILING.test(url)) url = url.slice(0, -1);
    else if (url.endsWith(")") && count(url, "(") < count(url, ")")) url = url.slice(0, -1);
    else if (url.endsWith("]") && count(url, "[") < count(url, "]")) url = url.slice(0, -1);
    else return url;
  }
}

function count(text: string, char: string): number {
  return text.split(char).length - 1;
}

/** A safe http or https address, or null. */
function safe(url: string): string | null {
  try {
    const parsed = new URL(url);
    return parsed.protocol === "http:" || parsed.protocol === "https:" ? parsed.href : null;
  } catch {
    return null;
  }
}

/** Plain text cut into runs of text and links, in order. */
export function linkParts(text: string): Part[] {
  const parts: Part[] = [];
  let from = 0;
  for (const match of text.matchAll(ADDRESS)) {
    const url = trim(match[0]);
    const href = safe(url);
    if (!href || url.length <= "https://".length) continue;
    const at = match.index;
    if (at > from) parts.push({ text: text.slice(from, at) });
    parts.push({ text: url, href });
    from = at + url.length;
  }
  if (from < text.length) parts.push({ text: text.slice(from) });
  return parts;
}

/** Turn the plain-text addresses inside `root` into links. Existing links, code and
 * preformatted blocks are left alone. Builds DOM nodes, never HTML strings. */
export function linkify(root: HTMLElement): void {
  const walker = root.ownerDocument.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  const texts: Text[] = [];
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    if (!inside(node, root)) texts.push(node as Text);
  }
  for (const node of texts) {
    const parts = linkParts(node.data);
    if (!parts.some((p) => p.href)) continue;
    const doc = root.ownerDocument;
    const pieces = parts.map((p) => (p.href ? anchor(doc, p.href, p.text) : doc.createTextNode(p.text)));
    node.replaceWith(...pieces);
  }
}

function inside(node: Node, root: HTMLElement): boolean {
  for (let el = node.parentElement; el && el !== root; el = el.parentElement) {
    if (SKIP.has(el.tagName)) return true;
  }
  return false;
}

function anchor(doc: Document, href: string, text: string): HTMLAnchorElement {
  const a = doc.createElement("a");
  a.href = href;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  a.textContent = text;
  return a;
}
