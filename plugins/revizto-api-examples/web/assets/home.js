/* Home page: what this is, and one card per tool. */
(async function () {
  const {mk} = RV;
  try { await RV.ready; } catch (e) { return; }
  const host = document.getElementById('tools');
  for (const t of RV.tools) {
    const a = mk('a', 'ap-card ap-tile'); a.href = t.path;
    a.append(mk('h3', '', t.title), mk('p', '', t.summary), mk('span', 'go', 'Open →'));
    host.append(a);
  }
})();
