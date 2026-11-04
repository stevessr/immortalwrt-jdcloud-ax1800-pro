"""Real LuCI templates/modules, with explicit isolated ubus and system fixtures.
Run: uv run --with playwright python package/custom/luci-theme-sakura/tests/browser.py
"""
import json
import subprocess
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

THEME = Path(__file__).resolve().parents[1]
FW = THEME.parents[2]
BASE = FW / 'feeds/luci/modules/luci-base'
PACKAGE = Path(os.environ['SAKURA_PACKAGE_ROOT']) if os.environ.get('SAKURA_PACKAGE_ROOT') else None
TEMPLATES = PACKAGE/'usr/share/ucode/luci/template' if PACKAGE else THEME/'ucode/template'
ASSETS = PACKAGE/'www' if PACKAGE else THEME/'htdocs'
OUT = Path(os.environ.get('SAKURA_TEST_OUTPUT', '/tmp/sakura-tests'))
OUT.mkdir(parents=True, exist_ok=True)

def render(mode):
    return subprocess.check_output([str(FW/'staging_dir/host/bin/ucode'), '-L', str(THEME/'tests/stubs/*.uc'), '-D', f'TEMPLATES={TEMPLATES}', '-D', f'BASE={BASE}', '-D', f'MODE={mode}', str(THEME/'tests/render.uc')], text=True)

PAGES = {mode: render(mode) for mode in ('main', 'login', 'dashboard')}
def node(title, children=None):
    return {'title': title, 'satisfied': True, 'children': children or {}}
MENU = node('root', {'admin': node('Administration', {'status': node('Status', {'overview': node('Overview')}), 'network': node('Network', {'interfaces': node('Interfaces'), 'wireless': node('Wireless')})})})
posts = []
fault = False
counter = 0
idle_traffic = False
wifi_empty = False
def route(req):
    global idle_traffic, wifi_empty
    from urllib.parse import urlparse
    path = urlparse(req.request.url).path
    if path.startswith('/luci-static/'):
        rel = path.lstrip('/')
        for root in (ASSETS, BASE/'htdocs'):
            f = root/rel
            if f.is_file():
                mime = 'text/javascript' if f.suffix == '.js' else 'text/css' if f.suffix == '.css' else 'image/svg+xml' if f.suffix == '.svg' else 'image/png'
                return req.fulfill(body=f.read_bytes(), content_type=mime)
        return req.fulfill(status=404, body=path)
    if path == '/ubus/':
        msg = req.request.post_data_json
        def reply(m):
            global counter, idle_traffic, wifi_empty
            params = m.get('params', [])
            data = {'access': True} if len(params)>2 and params[2] == 'access' else {'entries': []} if len(params)>2 and params[2] == 'list' else {}
            if len(params)>2:
                obj, method = params[1:3]
                if fault and (obj, method) not in (('system','board'),):
                    return {'jsonrpc':'2.0','id':m.get('id'),'result':[6]}
                if obj == 'system' and method == 'board': data = {'hostname':'Sakura Gateway','model':'Test router','kernel':'6.18','system':'ARM64','release':{'description':'ImmortalWrt fixture'}}
                if obj == 'system' and method == 'info':
                    if fault: return {'jsonrpc':'2.0','id':m.get('id'),'result':[6]}
                    data = {'uptime':123456,'load':[32768,16384,65536],'memory':{'total':1024**3,'available':512*1024**2},'root':{'total':1024**2,'used':1024*100,'free':1024*924},'tmp':{'total':512*1024,'used':112*1024,'free':400*1024},'swap':{'total':536870912,'free':402653184}}
                if obj == 'network.interface': data = {'interface':[{'interface':'wan','up':True,'l3_device':'eth1','proto':'dhcp','uptime':1234,'route':[{'mask':0,'nexthop':'192.0.2.1'}], 'ipv4-address':[{'address':'192.0.2.10','mask':24}],'dns-server':['192.0.2.1']},{'interface':'lan','up':True,'l3_device':'br-lan','ipv4-address':[{'address':'192.168.1.1','mask':24}]}]}
                if obj == 'network.device':
                    if not idle_traffic: counter += 50000
                    data = {'statistics':{'rx_bytes':counter,'tx_bytes':counter//2}}
                if obj == 'luci-rpc' and method == 'getWirelessDevices':
                    data = {'radio0':{'interfaces':[{'ifname':'phy0-ap0','config':{'mode':'ap','ssid':'Sakura-AP','network':['lan']}}]}}
                if obj == 'luci-rpc' and method == 'getHostHints':
                    data = {'AA:BB:CC:DD:EE:FF':{'name':'phone-fixture','ipaddrs':['192.168.1.123'],'ip6addrs':[]}}
                if obj == 'iwinfo' and method == 'assoclist':
                    data = {'results':[] if wifi_empty else [{'mac':'AA:BB:CC:DD:EE:FF','signal':-52,'noise':-95}]}
            return {'jsonrpc':'2.0','id':m.get('id'), 'result':[0,data]}
        return req.fulfill(json= [reply(m) for m in msg] if isinstance(msg,list) else reply(msg))
    if path.endswith('/admin/menu'):
        return req.fulfill(json=MENU)
    if '/admin/translations/' in path:
        return req.fulfill(body='',content_type='text/javascript')
    if req.request.method == 'POST':
        posts.append(req.request.post_data)
        return req.fulfill(body='Test login submitted; not device authentication',content_type='text/html')
    return req.fulfill(body=PAGES['login' if path.endswith('/login') else 'dashboard' if path.endswith('/dashboard') else 'main'],content_type='text/html')

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'), headless=True, args=['--no-sandbox'])
    for width in (1440, 1024, 390):
        for mode in ('light','dark'):
            ctx = browser.new_context(viewport={'width':width,'height':1000}, color_scheme=mode)
            ctx.route('**/*', route)
            page = ctx.new_page()
            errors=[]
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto('http://sakura.test/cgi-bin/luci/admin/status/overview')
            page.wait_for_function('window.L && L.loaded && window.testMap')
            page.get_by_text('Network settings', exact=True).wait_for()
            assert page.locator('#topmenu > li').count() == 2
            trigger = page.locator('#topmenu > li').filter(has_text='Network').locator(':scope > a')
            trigger.focus(); trigger.press('Enter')
            assert trigger.get_attribute('aria-expanded') == 'true'
            link = page.locator('#topmenu a').filter(has_text='Interfaces')
            assert link.is_visible()
            assert link.get_attribute('href') == '/cgi-bin/luci/admin/network/interfaces'
            trigger.press('Tab')
            assert link.evaluate('(e)=>e===document.activeElement')
            link.press('Escape')
            assert trigger.get_attribute('aria-expanded') == 'false'
            assert not link.is_visible()
            trigger.click()
            assert link.is_visible()
            page.locator('h2').click()
            assert not link.is_visible()
            assert page.locator('html').get_attribute('data-darkmode') == str(mode=='dark').lower()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'horizontal overflow'
            name = page.locator('input[id$=".name"]')
            name.fill('My network')
            mtu = page.locator('input[id$=".mtu"]')
            mtu.fill('1'); mtu.blur()
            assert not page.evaluate("testMTU.isValid('test')"), 'invalid MTU accepted'
            mtu.fill('1500'); mtu.blur()
            assert page.evaluate("testMTU.isValid('test')")
            page.screenshot(path=str(OUT/f'form-{width}-{mode}.png'),full_page=True)
            page.goto('http://sakura.test/dashboard')
            page.locator('.sk-dashboard .sk-card').first.wait_for()
            assert page.locator('.sk-metric').count() == 6
            theme_tokens_match = page.locator('.sk-dashboard').evaluate("(e) => ['--md-primary','--md-surface','--md-on-surface','--md-outline-variant'].every(name => getComputedStyle(e).getPropertyValue(name).trim() === getComputedStyle(document.documentElement).getPropertyValue(name).trim())")
            assert theme_tokens_match, 'overview palette must match Sakura MD3 root tokens in both color schemes'
            assert page.locator('.sk-card').first.evaluate("(e) => getComputedStyle(e).borderRadius") == '24px', 'MD3 section cards use large shape'
            assert page.locator('.sk-metric').first.evaluate("(e) => getComputedStyle(e).borderRadius") == '16px', 'MD3 metric cards use medium shape'
            load_metric = page.locator('.sk-metric').filter(has_text='系统负载')
            assert load_metric.locator('.sk-metric-value').inner_text() == '0.50'
            assert page.locator('.sk-metric').filter(has_text='CPU 使用率').count() == 0, 'load average must not be presented as CPU percentage'
            assert page.locator('.sk-path-node').count() == 3
            assert '192.0.2.1' in page.locator('.sk-path-node').first.inner_text()
            assert page.locator('.sk-path-branches .sk-path-node').filter(has_text='lan').count() == 1
            assert page.locator('.sk-metric').filter(has_text='内存').locator('.sk-metric-value').inner_text() == '50% 可用'
            expected_columns = 6 if width > 1100 else 3 if width > 700 else 2
            assert len(page.locator('.sk-metrics').evaluate('(e)=>getComputedStyle(e).gridTemplateColumns.split(" ")')) == expected_columns

            assert page.locator('.sk-health .sk-h').count() == 4
            assert '运行正常' in page.locator('.sk-verdict').inner_text()
            assert page.locator('.sk-health .sk-h').filter(has_text='50% 可用').count() == 1
            assert '50%' in page.locator('.sk-mem-pct').inner_text()
            assert page.locator('.sk-stack .sk-seg-used').count() == 1
            assert page.get_by_text('0.50',exact=True).count() == 1
            assert page.locator('.sk-store-row').count() == 3
            assert '已用 100.0 MiB' in page.locator('.sk-store-row').first.inner_text()
            assert page.locator('.sk-error').count() == 0
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            page.locator('.sk-chart polyline').first.wait_for(timeout=12000)
            assert page.locator('.sk-chart .sk-area').count() == 2
            # Wireless clients: one real fixture AP (phy0-ap0) and one associated station.
            wifi_card = page.locator('.sk-card').filter(has_text='已连接无线终端')
            assert wifi_card.count() == 1
            client_row = wifi_card.locator('.sk-details').filter(has_text='AA:BB:CC:DD:EE:FF')
            assert client_row.count() == 1, 'associated client MAC must be listed'
            client_text = client_row.inner_text()
            assert 'Sakura-AP' in client_text, 'client row must show its AP SSID'
            assert 'phy0-ap0' in client_text, 'client row must show its wireless interface'
            assert 'lan' in client_text, 'client row must show the configured logical network'
            assert 'phone-fixture' in client_text, 'host hint enriches the associated client'
            # WAN flow: live counters -> packets animate on the gateway link.
            flow = page.locator('.sk-path-link.sk-flow')
            assert flow.count() == 1
            rx_animation = 'sk-packet-forward-vertical' if width <= 700 else 'sk-packet-forward'
            tx_animation = 'sk-packet-reverse-vertical' if width <= 700 else 'sk-packet-reverse'
            assert flow.locator('.sk-packet-rx').evaluate("(e) => getComputedStyle(e).animationName") == rx_animation, 'RX packet must move gateway-to-router along responsive path'
            assert flow.locator('.sk-packet-tx').evaluate("(e) => getComputedStyle(e).animationName") == tx_animation, 'TX packet must move router-to-gateway along responsive path'
            page.screenshot(path=str(OUT/f'dashboard-{width}-{mode}.png'),full_page=True)
            if width == 1440 and mode == 'light':
                idle_traffic = True
                wifi_empty = True
                page.locator('.sk-path-flow-note').filter(has_text='当前采样速率为 0').wait_for(timeout=12000)
                page.locator('.sk-wifi-card').get_by_text('当前无已关联的无线终端').wait_for(timeout=12000)
                assert page.locator('.sk-path-link.sk-flow').count() == 0, 'zero measured rate must keep the path static'
                assert page.locator('.sk-wifi-card .sk-details').count() == 0, 'empty assoclist must not retain stale clients'
                idle_traffic = False
                wifi_empty = False
                page.locator('.sk-path-link.sk-flow').wait_for(timeout=12000)
                page.locator('.sk-wifi-card .sk-details').filter(has_text='AA:BB:CC:DD:EE:FF').wait_for(timeout=12000)
                fault = True
                page.locator('.sk-error').wait_for(timeout=12000)
                assert page.locator('.sk-chip-warn').count() == 1
                assert page.locator('.sk-metric').filter(has_text='内存').locator('.sk-metric-value').inner_text() == '—'
                assert page.locator('.sk-metric').filter(has_text='存储').locator('.sk-metric-value').inner_text() == '—'
                assert page.get_by_text('50%').count() == 0, 'stale memory shown as current'
                assert page.locator('.sk-path-link.sk-flow').count() == 0, 'missing WAN counters must keep the path static'
                assert page.get_by_text('数据不可用',exact=True).count() == 3, 'missing checks must say unavailable, not zero'
                fault = False
                page.locator('.sk-error').wait_for(state='detached',timeout=12000)
                assert page.locator('.sk-metric').filter(has_text='内存').locator('.sk-metric-value').inner_text() == '50% 可用'
            if width == 1440 and mode == 'light':
                # Reduced motion: packets must not animate, static path preserved.
                ctx2 = browser.new_context(viewport={'width':1440,'height':1000}, color_scheme='light', reduced_motion='reduce')
                ctx2.route('**/*', route)
                page2 = ctx2.new_page()
                errors2=[]
                page2.on('pageerror', lambda e: errors2.append(str(e)))
                page2.goto('http://sakura.test/dashboard')
                page2.locator('.sk-dashboard .sk-card').first.wait_for()
                page2.locator('.sk-chart polyline').first.wait_for(timeout=12000)
                assert page2.locator('.sk-path-link.sk-flow').count() == 1
                assert page2.locator('.sk-flow .sk-packet-rx').evaluate("(e) => getComputedStyle(e).animationName") == 'none', 'reduced motion must disable packet animation'
                assert page2.locator('.sk-flow .sk-packet-tx').evaluate("(e) => getComputedStyle(e).animationName") == 'none', 'reduced motion must disable packet animation'
                assert page2.locator('.sk-path-node').count() == 3, 'static path remains under reduced motion'
                assert not errors2, errors2
                ctx2.close()
            page.goto('http://sakura.test/login')
            assert page.locator('input[type=password]').evaluate('(e)=>e===document.activeElement')
            page.locator('input[type=password]').fill('fixture-only')
            page.screenshot(path=str(OUT/f'login-{width}-{mode}.png'),full_page=True)
            page.locator('input[type=password]').press('Enter')
            page.wait_for_url('**/login')
            page.get_by_text('Test login submitted; not device authentication').wait_for()
            assert 'luci_password=fixture-only' in posts[-1]
            assert not errors, errors
            print(f'PASS {width}px {mode}: menu/form, six dashboard metrics, logical path, memory/storage/traffic, fault recovery, no overflow or page errors')
            ctx.close()
    browser.close()
(OUT/'result.json').write_text(json.dumps({'passed':True,'variants':6,'scope':'Real LuCI templates/client modules; six live summary metrics, logical gateway/router/interface path with measured WAN flow animation, connected Wi-Fi clients (assoclist + host hints), health checks, memory composition, storage, traffic polling, failure/recovery, reduced-motion accessibility, responsive 1440/1024/390 layout; mocked RPC; no router changes'},indent=2))
