// Quais arquivos a extensão do navegador precisa: quem diz é o manifest dela. Lista fixa aqui já deixou a extensão sem um arquivo novo
const fs = require('fs'), path = require('path');
const SEMPRE = ['manifest.json', 'popup.html', 'popup.js', 'popup.css', 'opcoes.html', 'opcoes.js'];
const limpo = (f) => /^[\w-]+\.(js|css|html|png|json)$/.test(f); // só nomes simples: nada de pasta nem ".."
function arquivos(m) {
  const l = [...SEMPRE, m.background && m.background.service_worker, m.options_page, m.action && m.action.default_popup, ...Object.values(m.icons || {}), ...Object.values((m.action && m.action.default_icon) || {})];
  for (const c of m.content_scripts || []) l.push(...(c.js || []), ...(c.css || []));
  const r = [...new Set(l.filter(Boolean))], ruim = r.find((f) => !limpo(f)); if (ruim) throw new Error('Arquivo estranho na extensão: ' + ruim);
  return r;
}
const le = (p) => { try { return JSON.parse(fs.readFileSync(path.join(p, 'manifest.json'), 'utf8')); } catch { return null; } };
const inteira = (p) => { const m = le(p); try { return !!m && arquivos(m).every((f) => fs.existsSync(path.join(p, f))); } catch { return false; } };
module.exports = { arquivos, le, inteira };
