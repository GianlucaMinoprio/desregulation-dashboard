// Only bind authored markup, before rendering any conversation or editable text.
// Keep the original nodes, so changing languages never reloads or stores a draft.
const language = (() => {
  const requested = new URL(location.href).searchParams.get('lang');
  let selected = ['es', 'en'].includes(requested) ? requested : '';
  const labels = __LABELS__;
  const t = text => selected === 'en' && Object.hasOwn(labels, text) ? labels[text] : text;
  const url = input => {
    const link = new URL(input, location.href);
    if (selected) link.searchParams.set('lang', selected);
    return link;
  };
  function bind(root) {
    const edits = [];
    function capture(node, property) {
      const original = node[property], key = original.trim();
      if (Object.hasOwn(labels, key)) {
        edits.push(() => { node[property] = original.replace(key, () => t(key)); });
      }
    }
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: node => node.parentElement.closest('script,style,noscript,textarea,[data-source]')
        ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT
    });
    while (walker.nextNode()) capture(walker.currentNode, 'data');
    for (const node of root.querySelectorAll('[aria-label],[placeholder],[title]')) {
      for (const name of ['aria-label', 'placeholder', 'title']) {
        if (node.hasAttribute(name)) capture(node.getAttributeNode(name), 'value');
      }
    }
    const render = () => edits.forEach(edit => edit());
    render();
    return render;
  }
  const refresh = bind(document.body);
  const title = document.title;
  const header = document.querySelector('header');
  const group = document.createElement('div');
  group.className = 'language';
  group.setAttribute('role', 'group');
  for (const [code, name] of [['es', 'Español'], ['en', 'English']]) {
    const button = document.createElement('button');
    button.type = 'button';
    button.lang = code;
    button.textContent = code.toUpperCase();
    button.setAttribute('aria-label', name);
    button.onclick = () => {
      selected = code;
      history.replaceState(history.state, '', url(location.href));
      apply();
      document.dispatchEvent(new Event('guide-language'));
      button.focus({preventScroll:true});
    };
    group.append(button);
  }
  header.append(group);
  const links = [...document.querySelectorAll('a[data-guide]')];
  function apply() {
    document.documentElement.lang = selected === 'en' ? 'en' : 'es-AR';
    document.title = t(title);
    group.setAttribute('aria-label', selected === 'en' ? 'Language' : 'Idioma');
    for (const button of group.children) {
      button.setAttribute('aria-pressed', String((selected || 'es') === button.lang));
    }
    refresh();
    for (const link of links) link.href = url(link.href).href;
  }
  apply();
  return {t, url, bind, get english() { return selected === 'en'; }};
})();
const {t} = language;
