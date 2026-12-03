// Parse locally, then rebuild only permitted elements; never insert model HTML into the live DOM.
function renderMarkdown(target, source) {
  const allowed = new Set('P BR H1 H2 H3 H4 H5 H6 STRONG EM DEL UL OL LI BLOCKQUOTE PRE CODE HR TABLE THEAD TBODY TR TH TD A'.split(' '));
  try {
    const template = document.createElement('template');
    template.innerHTML = marked.parse(String(source), {gfm:true, breaks:true});
    function clean(node, parent) {
      if (node.nodeType === 3) { parent.append(document.createTextNode(node.textContent)); return; }
      if (node.nodeType !== 1) return;
      if (['SCRIPT','STYLE','IFRAME','OBJECT','SVG','MATH','TEMPLATE'].includes(node.tagName)) return;
      if (!allowed.has(node.tagName)) { for (const child of node.childNodes) clean(child,parent); return; }
      const el = document.createElement(node.tagName.toLowerCase());
      if (node.tagName === 'A') {
        try { const url = new URL(node.getAttribute('href')); if (['https:','http:','mailto:'].includes(url.protocol)) { el.href=url.href; el.target='_blank'; el.rel='noopener noreferrer'; } } catch (_) {}
      }
      if (node.tagName === 'OL' && /^\d+$/.test(node.getAttribute('start') || '')) el.start=Number(node.getAttribute('start'));
      for (const child of node.childNodes) clean(child,el);
      parent.append(el);
    }
    const fragment=document.createDocumentFragment();
    for (const child of template.content.childNodes) clean(child,fragment);
    target.replaceChildren(fragment);
  } catch (_) { target.textContent=String(source); }
}
