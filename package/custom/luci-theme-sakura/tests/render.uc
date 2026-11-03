// Compile and render the unmodified production templates with isolated test data.
let env = {
 theme: 'sakura', media: '/luci-static/sakura', resource: '/luci-static/resources',
 dispatcher: { lang: 'en', build_url: (...p) => '/cgi-bin/luci/' + join('/', p), lookup: () => true, rollback_pending: () => null },
 ubus: { call: () => ({ hostname: 'Sakura Test', rootfs_type: 'squashfs' }) },
 http: { prepare_content: () => {}, getenv: (k) => k == 'SCRIPT_NAME' ? '/cgi-bin/luci' : k == 'DOCUMENT_ROOT' ? '/www' : '' },
 ctx: { request_path: ['admin', 'status', 'overview'], path: ['admin', 'status', 'overview'], authsession: 'test', authtoken: 'test' },
 config: { main: {}, apply: {} }, dispatched: { title: 'Overview' },
 version: { luciname: 'LuCI', luciversion: 'test', distname: 'Isolated fixture', distversion: '1' },
 _: (s) => s, striptags: (s) => replace(s, /<[^>]*>/g, ''), entityencode: (s) => replace(replace(replace(s ?? '', '&', '&amp;'), '<', '&lt;'), '"', '&quot;'),
 duser: 'root', blank_page: false
};
function include(path, extra) {
 let dir = index(path, 'themes/') == 0 ? TEMPLATES + '/' : BASE + '/ucode/template/';
 let previous = env;
 env = { ...env, ...(extra ?? {}) };
 call(loadfile(dir + path + '.ut', { raw_mode: false }), null, env);
 env = previous;
}
env.include = include;
if (MODE == 'login') {
 include('themes/sakura/sysauth');
} else {
 include('header');
 if (MODE == 'dashboard') {
  print('<div id="view"></div><script>L.require("ui").then(ui=>ui.instantiateView("sakura.overview"));</script>');
 } else print('<div id="view"></div><script>L.require("form").then(async function(form) { let m = new form.JSONMap({ test: { ".type": "test", name: "Sakura", mtu: "1500" } }, "Network settings", "Isolated form fixture; no device writes"); let s=m.section(form.NamedSection,"test","test"); s.option(form.Value,"name","Network name"); let o=s.option(form.Value,"mtu","MTU"); o.datatype="range(576,9000)"; document.querySelector("#view").appendChild(await m.render()); window.testMap=m; window.testMTU=o; });</script>');
 include('footer');
}
