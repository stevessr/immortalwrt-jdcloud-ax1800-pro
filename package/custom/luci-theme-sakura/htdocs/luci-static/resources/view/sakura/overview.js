'use strict';
'require view';
'require rpc';
'require poll';

const board = rpc.declare({ object: 'system', method: 'board', reject: true });
const info = rpc.declare({ object: 'system', method: 'info', reject: true });
const interfaces = rpc.declare({ object: 'network.interface', method: 'dump', reject: true });
const device = rpc.declare({ object: 'network.device', method: 'status', params: ['name'], reject: true });
const wirelessDevs = rpc.declare({ object: 'luci-rpc', method: 'getWirelessDevices', reject: true });
const hostHints = rpc.declare({ object: 'luci-rpc', method: 'getHostHints', reject: true });
const assoclist = rpc.declare({ object: 'iwinfo', method: 'assoclist', params: ['device'], reject: true, expect: { results: [] } });
const dash = '—';

function bytes(n) {
	if (!Number.isFinite(n) || n < 0) return dash;
	const units = ['B', 'KiB', 'MiB', 'GiB', 'TiB']; let i = 0;
	while (n >= 1024 && i < units.length - 1) { n /= 1024; i++; }
	return n.toFixed(i ? 1 : 0) + ' ' + units[i];
}
function percent(part, whole) {
	return Number.isFinite(part) && Number.isFinite(whole) && whole > 0 ? Math.min(100, Math.max(0, Math.round(part / whole * 100))) : null;
}
function kib(n) { return Number.isFinite(n) ? n * 1024 : null; }
function normMac(s) { return typeof s === 'string' ? s.trim().toUpperCase() : ''; }
function duration(n) {
	if (!Number.isFinite(n)) return dash;
	return Math.floor(n / 86400) + ' 天 ' + Math.floor(n % 86400 / 3600) + ' 小时 ' + Math.floor(n % 3600 / 60) + ' 分';
}
function details(rows) {
	return E('dl', { 'class': 'sk-details' }, rows.map(r => E('div', {}, [E('dt', {}, r[0]), E('dd', {}, (r[1] === undefined || r[1] === null || r[1] === '') ? dash : r[1])])));
}
function card(title, content, cls) {
	return E('section', { 'class': 'sk-card ' + (cls || '') }, [E('h3', {}, title)].concat(content));
}
function swatch(cls, label, value) {
	return E('span', { 'class': 'sk-kv' }, [E('span', { 'class': 'sk-sw ' + cls, 'aria-hidden': 'true' }), E('span', { 'class': 'sk-muted' }, label), E('strong', {}, (value === undefined || value === null) ? dash : value)]);
}
function stackBar(segments, available, label) {
	const attrs = { 'class': 'sk-stack', 'role': 'meter', 'aria-label': label, 'aria-valuemin': 0, 'aria-valuemax': 100 };
	if (available !== null) attrs['aria-valuenow'] = available;
	const el = E('div', attrs);
	segments.forEach(s => { if (Number.isFinite(s.width) && s.width > 0.05) el.appendChild(E('span', { 'class': 'sk-seg ' + s.cls, style: 'width:' + s.width.toFixed(2) + '%' })); });
	return el;
}
function storageRow(label, kind, used, free, total) {
	const ratio = percent(used, total);
	const tone = ratio === null ? 'unknown' : ratio >= 95 ? 'error' : ratio >= 85 ? 'warn' : 'ok';
	const facts = (used !== null && total !== null) ? '已用 ' + bytes(used) + (free !== null ? ' · 空闲 ' + bytes(free) : '') + ' · 共 ' + bytes(total) : dash;
	const attrs = { 'class': 'sk-bar sk-tone-' + tone, 'role': 'meter', 'aria-label': label + ' 使用率', 'aria-valuemin': 0, 'aria-valuemax': 100 };
	if (ratio !== null) attrs['aria-valuenow'] = ratio;
	return E('div', { 'class': 'sk-store-row' }, [
		E('div', { 'class': 'sk-store-name' }, [E('strong', {}, label), E('span', { 'class': 'sk-muted' }, kind)]),
		E('div', attrs, ratio === null ? [] : [E('span', { style: 'width:' + ratio + '%' })]),
		E('div', { 'class': 'sk-store-facts sk-muted' }, facts)
	]);
}
const healthIcons = { ok: '✓', warn: '!', error: '×', unknown: '·' };
function healthCell(check) {
	return E('div', { 'class': 'sk-h sk-h-' + check.state }, [
		E('span', { 'class': 'sk-h-icon', 'aria-hidden': 'true' }, healthIcons[check.state] || healthIcons.unknown),
		E('div', { 'class': 'sk-h-body' }, [E('b', {}, check.label), E('p', { 'class': 'sk-muted' }, check.detail || dash)])
	]);
}
function metricCard(label, value, detail, state) {
	return E('section', { 'class': 'sk-metric sk-metric-' + (state || 'unknown') }, [
		E('div', { 'class': 'sk-metric-heading' }, [E('span', { 'class': 'sk-metric-led', 'aria-hidden': 'true' }), label]),
		E('strong', { 'class': 'sk-metric-value' }, value || dash),
		E('p', { 'class': 'sk-metric-detail sk-muted' }, detail || dash)
	]);
}
function pathNode(label, title, detail, state) {
	return E('div', { 'class': 'sk-path-node sk-path-' + (state || 'unknown') }, [
		E('div', { 'class': 'sk-path-label' }, label),
		E('strong', { 'class': 'sk-path-title' }, title || dash),
		E('p', { 'class': 'sk-path-detail' }, detail || dash)
	]);
}
function verdictOf(checks) {
	if (checks.some(c => c.state === 'error')) return ['error', '存在异常项'];
	if (checks.some(c => c.state === 'warn')) return ['warn', '有需要注意的项'];
	if (checks.length && checks.every(c => c.state === 'ok')) return ['ok', '运行正常'];
	return ['unknown', '部分数据不可用'];
}
function niceTop(v) {
	if (!Number.isFinite(v) || v <= 0) return 1;
	const pow = Math.pow(1024, Math.floor(Math.log(v) / Math.log(1024)));
	const ratio = v / pow;
	for (const m of [1, 2, 5, 10, 20, 50, 100, 200, 500, 1024]) if (ratio <= m) return m * pow;
	return 1024 * pow;
}
function chart(samples, top) {
	const ns = 'http://www.w3.org/2000/svg';
	const svg = document.createElementNS(ns, 'svg');
	Object.entries({ viewBox: '0 0 600 160', preserveAspectRatio: 'none', 'class': 'sk-chart', role: 'img', 'aria-label': 'WAN 接口最近采样的接收与发送速率趋势' }).forEach(([k,v]) => svg.setAttribute(k,v));
	function add(tag, attrs, parent) { const e = document.createElementNS(ns, tag); Object.entries(attrs).forEach(([k,v]) => e.setAttribute(k,v)); (parent || svg).appendChild(e); return e; }
	const defs = add('defs', {});
	[['sk-grad-rx', '--md-primary'], ['sk-grad-tx', '--md-tertiary']].forEach(([id, token]) => {
		const g = add('linearGradient', { id, x1: 0, y1: 0, x2: 0, y2: 1 }, defs);
		add('stop', { offset: '0%', style: 'stop-color:var(' + token + ');stop-opacity:.28' }, g);
		add('stop', { offset: '100%', style: 'stop-color:var(' + token + ');stop-opacity:0' }, g);
	});
	[20,80,140].forEach(y => add('line', { x1: 0, y1: y, x2: 600, y2: y }));
	if (samples.length > 1 && Number.isFinite(top) && top > 0) {
		const x = i => i * 600 / (samples.length - 1);
		const y = v => 140 - Math.min(1, v / top) * 120;
		['rx','tx'].forEach(key => {
			const pts = samples.map((s, i) => x(i).toFixed(1) + ',' + y(s[key]).toFixed(1));
			add('path', { 'class': 'sk-area', d: 'M ' + pts[0] + ' L ' + pts.slice(1).join(' L ') + ' L ' + x(samples.length - 1).toFixed(1) + ',140 L 0,140 Z', fill: 'url(#sk-grad-' + key + ')' });
			add('polyline', { 'class': 'sk-' + key, points: pts.join(' ') });
			add('circle', { 'class': 'sk-dot sk-dot-' + key, cx: x(samples.length - 1).toFixed(1), cy: y(samples[samples.length - 1][key]).toFixed(1), r: 3.5 });
		});
	}
	return svg;
}

return view.extend({
	samples: null,
	previous: null,
	async snapshot() {
		const result = await Promise.allSettled([board(), info(), interfaces()]);
		const errors = [];
		const values = result.map((r,i)=>{ if(r.status==='fulfilled')return r.value; errors.push(['系统信息','系统指标','网络接口'][i]); return null; });
		const list = values[2]?.interface || [];
		const wan = list.find(i => i.up && i.interface !== 'loopback' && (i.route || []).some(r => r.mask === 0)) || list.find(i=>i.interface === 'wan') || null;
		let stats = null;
		if(wan?.up && wan.l3_device) {
			try { stats = (await device(wan.l3_device)).statistics; if(!stats) errors.push('流量统计'); }
			catch(e) { errors.push('流量统计'); }
		}
		/* Wi-Fi 接入点与当前关联终端：luci-rpc.getWirelessDevices 给出 interfaces[].ifname/config，
		   仅对 AP/AP-WDS 调 iwinfo.assoclist 取当前在线终端；getHostHints 仅补充已知名称/IP。 */
		let wifi = { ok:null, aps:[], clients:[] };
		try {
			const radios = await wirelessDevs();
			if(radios && typeof radios === 'object') {
				for(const radio of Object.values(radios)) {
					for(const iface of Array.isArray(radio?.interfaces) ? radio.interfaces : []) {
						const ifname = typeof iface?.ifname === 'string' && iface.ifname ? iface.ifname : null;
						const config = iface?.config && typeof iface.config === 'object' ? iface.config : {};
						const mode = (typeof config.mode === 'string' ? config.mode : '').toLowerCase();
						if(mode !== 'ap' && mode !== 'ap-wds') continue;
						const networks = Array.isArray(config.network) ? config.network.filter(n => typeof n === 'string' && n) : (typeof config.network === 'string' && config.network ? config.network.split(/\s+/) : []);
						wifi.aps.push({ ifname, ssid: typeof config.ssid === 'string' ? config.ssid : null, networks });
					}
				}
			}
		}
		catch(e) { wifi.ok = false; errors.push('无线接口'); }
		let hints = null;
		try { hints = await hostHints(); } catch(e) { /* Optional metadata; active MACs remain available. */ }
		for(const ap of wifi.aps) {
			if(!ap.ifname) { ap.state = 'unknown'; continue; }
			try {
				const stations = await assoclist(ap.ifname);
				if(!Array.isArray(stations)) { ap.state = 'unknown'; errors.push('无线终端'); continue; }
				ap.state = 'ok';
				for(const station of stations) {
					const mac = normMac(station?.mac);
					if(!mac) continue;
					const hint = hints && typeof hints === 'object' ? (hints[mac] || hints[mac.toLowerCase()]) : null;
					wifi.clients.push({
						mac, ap,
						ssid: ap.ssid,
						ifname: ap.ifname,
						networks: ap.networks,
						name: hint && typeof hint.name === 'string' && hint.name ? hint.name : null,
						ip: hint && Array.isArray(hint.ipaddrs) && hint.ipaddrs.length ? String(hint.ipaddrs[0]) : (hint && Array.isArray(hint.ip6addrs) && hint.ip6addrs.length ? String(hint.ip6addrs[0]) : null)
					});
				}
			}
			catch(e) { ap.state = 'unknown'; errors.push('无线终端'); }
		}
		return { board:values[0], info:values[1], list, interfacesOK:!!values[2], wan, stats, wifi, errors, time:performance.now() };
	},
	load() { return this.snapshot(); },
	render(data) {
		if(!document.getElementById('sakura-overview-style'))
			document.head.appendChild(E('link',{'id':'sakura-overview-style',rel:'stylesheet',href:L.resource('view/sakura/overview.css')+'?v=2.2.2'}));
		this.samples=[]; this.previous=null;
		this.root=E('div', { 'class':'sk-dashboard' });
		this.paint(data);
		poll.add(async ()=> {
			const next=await this.snapshot();
			if(this.root.isConnected) this.paint(next);
		},5);
		return this.root;
	},
	paint(data) {
		const b=data.board || {}, s=data.info || {}, mem=s.memory || {};
		const availBytes = Number.isFinite(mem.available) ? mem.available : Number.isFinite(mem.free) ? mem.free+(mem.buffered||0)+(mem.cached||0) : null;
		const usedBytes = Number.isFinite(mem.total) && availBytes !== null ? Math.max(0, mem.total - availBytes) : null;
		const availPct = percent(availBytes, mem.total);
		const cacheRaw = (Number.isFinite(mem.buffered) || Number.isFinite(mem.cached)) ? (mem.buffered||0)+(mem.cached||0) : null;
		const cacheBytes = cacheRaw !== null && availBytes !== null ? Math.min(cacheRaw, availBytes) : cacheRaw;
		const freeBytes = availBytes !== null && cacheBytes !== null ? Math.max(0, availBytes - cacheBytes) : null;
		const stats=data.stats, name=data.wan?.l3_device;
		let rates=null, flow=null;
		if(stats && Number.isFinite(stats.rx_bytes) && Number.isFinite(stats.tx_bytes)) {
			const now={name,time:data.time,rx:stats.rx_bytes,tx:stats.tx_bytes};
			const prev=this.previous, dt=prev ? (now.time-prev.time)/1000 : 0;
			if(prev && prev.name===name && dt>0 && dt<20 && now.rx>=prev.rx && now.tx>=prev.tx) {
				rates={rx:(now.rx-prev.rx)/dt,tx:(now.tx-prev.tx)/dt}; this.samples.push(rates);
				if(this.samples.length>60)this.samples.shift();
			} else this.samples=[];
			this.previous=now;
			/* 动画仅代表实测流量：WAN 在线且有非零速率时才移动，方向 RX=网关→路由器、TX=路由器→网关 */
			flow = (data.wan?.up && rates && (rates.rx>0 || rates.tx>0))
				? { rx:rates.rx>0, tx:rates.tx>0 } : null;
		} else { this.previous=null; this.samples=[]; }
		const wan=data.wan;
		const uplinks = wan ? data.list.filter(i=>i.l3_device && i.l3_device===wan.l3_device && i.up) : [];
		const addresses = key => [...new Set(uplinks.flatMap(i=>(i[key]||[]).map(a=>a.address)))].join(', ');
		const dns = [...new Set(uplinks.flatMap(i=>i['dns-server']||[]))].join(', ');
		const firstAddr = addresses('ipv4-address') || addresses('ipv6-address');

		const checks=[];
		if(!data.interfacesOK) checks.push({ state:'unknown', label:'上行连接', detail:'接口数据不可读取' });
		else if(!wan) checks.push({ state:'unknown', label:'上行连接', detail:'未发现 WAN 接口' });
		else checks.push({ state:wan.up?'ok':'error', label:'上行连接', detail:wan.up ? ([wan.proto,firstAddr].filter(Boolean).join(' · ')||'接口已连接') : '接口未连接' });
		if(availPct===null) checks.push({ state:'unknown', label:'内存', detail:'数据不可用' });
		else checks.push({ state:availPct>=25?'ok':availPct>=10?'warn':'error', label:'内存', detail:availPct+'% 可用' });
		const rootUsed=kib(s.root?.used), rootFree=kib(s.root?.free), rootTotal=kib(s.root?.total);
		const rootPct=percent(rootUsed, rootTotal);
		if(rootPct===null) checks.push({ state:'unknown', label:'存储', detail:'数据不可用' });
		else checks.push({ state:rootPct<85?'ok':rootPct<95?'warn':'error', label:'存储', detail:rootPct+'% 已用' });
		const swapTotal=Number.isFinite(s.swap?.total)?s.swap.total:null, swapFree=Number.isFinite(s.swap?.free)?s.swap.free:null;
		if(swapTotal!==null && swapTotal>0) checks.push({ state:'ok', label:'交换区', detail:'已启用 · 已用 '+bytes(swapTotal-(swapFree||0))+' / '+bytes(swapTotal) });
		else checks.push({ state:'unknown', label:'交换区', detail:data.info ? '未启用' : '数据不可用' });
		const verdict=verdictOf(checks);

		let chartTop=null, peak=null;
		if(this.samples.length>1) {
			peak=this.samples.reduce((acc,smp)=>[Math.max(acc[0],smp.rx),Math.max(acc[1],smp.tx)],[0,0]);
			chartTop=niceTop(Math.max(peak[0],peak[1]));
		}

		const root=E('div');
		root.appendChild(E('div',{'class':'sk-hero'},[
			E('div',{},[
				E('div',{'class':'sk-eyebrow'},'Sakura · Network operations'),
				E('h2',{},'网络概述'),
				E('p',{'class':'sk-verdict sk-v-'+verdict[0]},[E('span',{'class':'sk-h-icon','aria-hidden':'true'},healthIcons[verdict[0]]||healthIcons.unknown),verdict[1]]),
				E('p',{'class':'sk-muted'},(b.hostname || '路由器')+' · 实时状态与逻辑网络路径')
			]),
			E('span',{'class':'sk-chip'+(data.errors.length?' sk-chip-warn':' sk-chip-ok'),'role':'status'},data.errors.length?'部分数据不可用':'已更新 '+new Date().toLocaleTimeString())
		]));
		if(data.errors.length)root.appendChild(E('div',{'class':'sk-error','role':'status'},'暂时无法读取：'+data.errors.join('、')+'。每 5 秒自动重试；缺失数据不会显示为 0。'));
		root.appendChild(E('div',{'class':'sk-health'},checks.map(healthCell)));

		const activeInterfaces = data.interfacesOK ? data.list.filter(i=>i.interface!=='loopback') : [];
		const connectedInterfaces = activeInterfaces.filter(i=>i.up);
		const downstream = activeInterfaces.filter(i=>i.interface!==wan?.interface && !(wan?.l3_device && i.l3_device===wan.l3_device));
		const loadValues = Array.isArray(s.load) ? s.load.map(v=>(v/65536).toFixed(2)) : null;
		const memoryState = availPct===null ? 'unknown' : availPct<10 ? 'error' : availPct<25 ? 'warn' : 'ok';
		const linkState = !data.interfacesOK || !wan ? 'unknown' : wan.up ? 'ok' : 'error';
		const wanConnected = data.interfacesOK && !!wan && wan.up;
		const wifi = data.wifi;
		const wifiOK = wifi.ok !== false;
		const wifiPartial = wifi.aps.some(ap => ap.state === 'unknown');
		const storageState = rootPct===null ? 'unknown' : rootPct>=95 ? 'error' : rootPct>=85 ? 'warn' : 'ok';
		const wanFlowLegend = wanConnected ? (flow ? '当前有数据流动' : (rates ? '当前采样速率为 0，无数据流动' : '等待连续两次有效采样')) : 'WAN 未连接，无数据流动';
		root.appendChild(E('div',{'class':'sk-metrics'},[
			metricCard('上行流量',rates?'↓ '+bytes(rates.rx)+'/s':dash,name?(rates?'↑ '+bytes(rates.tx)+'/s · '+name:'等待连续采样 · '+name):'WAN 接口不可用',linkState),
			metricCard('系统负载',loadValues?loadValues[0]:dash,'1 / 5 / 15 分钟 · '+(loadValues?loadValues.join(' / '):dash),'normal'),
			metricCard('内存',availPct===null?dash:availPct+'% 可用',bytes(availBytes)+' / '+bytes(mem.total)+' · 已用 '+bytes(usedBytes),memoryState),
			metricCard('逻辑接口',data.interfacesOK?connectedInterfaces.length+' / '+activeInterfaces.length:dash,data.interfacesOK?(connectedInterfaces.map(i=>i.interface).join(' · ')||'当前无已连接接口'):'接口数据不可用',data.interfacesOK?(connectedInterfaces.length?'ok':'warn'):'unknown'),
			metricCard('存储',rootPct===null?dash:rootPct+'% 已用',bytes(rootUsed)+' / '+bytes(rootTotal)+' · 空闲 '+bytes(rootFree),storageState),
			metricCard('运行时间',Number.isFinite(s.uptime)?Math.floor(s.uptime/3600)+' h':dash,duration(s.uptime),'normal')
		]));

		const defaultRoute = wan?.route?.find(r=>r.mask===0) || null;
		const gatewayTitle = defaultRoute?.nexthop || (defaultRoute?'默认路由已设置':'未发现默认路由');
		const lanInterface = downstream.find(i=>i.interface==='lan') || downstream.find(i=>i.up) || downstream[0];
		const lanAddresses = lanInterface ? [...(lanInterface['ipv4-address']||[]),...(lanInterface['ipv6-address']||[])].map(a=>a.address+'/'+a.mask).join(', ') : '';
		const gatewayDetail = [wan?.proto,wan?.l3_device,firstAddr?'WAN '+firstAddr:null].filter(Boolean).join(' · ');
		const routerDetail = [b.model||b.board_name,lanAddresses?'LAN '+lanAddresses:null,Number.isFinite(s.uptime)?duration(s.uptime):null].filter(Boolean).join(' · ');
		const pathBranches = [E('div',{'class':'sk-path-branch-title'},'其他逻辑接口')];
		if(!data.interfacesOK) pathBranches.push(E('p',{'class':'sk-muted'},'接口数据暂不可用'));
		else if(downstream.length) downstream.forEach(i=>{
			const ifaceAddresses=[...(i['ipv4-address']||[]),...(i['ipv6-address']||[])].map(a=>a.address+'/'+a.mask).join(', ');
			pathBranches.push(pathNode(i.interface,i.up?'已连接':'未连接',[i.l3_device||i.device,ifaceAddresses].filter(Boolean).join(' · '),i.up?'ok':'error'));
		});
		else pathBranches.push(E('p',{'class':'sk-muted'},'未发现其他逻辑接口'));
		const networkPath=E('div',{'class':'sk-path'},[
			pathNode('上游 / 默认网关',gatewayTitle,gatewayDetail||'上行接口详情不可用',!data.interfacesOK||!wan?'unknown':wan.up?'ok':'error'),
			E('span',{'class':'sk-path-link'+(flow?' sk-flow'+(flow.rx?' sk-flow-rx':'')+(flow.tx?' sk-flow-tx':''):'') ,'aria-hidden':'true'},
				flow ? [E('span',{'class':'sk-packet sk-packet-rx'}),E('span',{'class':'sk-packet sk-packet-tx'})] : []),
			pathNode('当前路由器',b.hostname||'路由器',routerDetail||'设备详情不可用',data.board?'ok':'unknown'),
			E('span',{'class':'sk-path-link','aria-hidden':'true'}),
			E('div',{'class':'sk-path-branches'},pathBranches)
		]);

		const grid=E('div',{'class':'sk-grid'});
		grid.appendChild(card('网络路径',[
			E('p',{'class':'sk-muted sk-path-caption'},'逻辑接口关系 · 不表示互联网可达'),
			networkPath,
			E('p',{'class':'sk-muted sk-path-flow-note'+(flow?'':' sk-path-flow-idle')}, wanFlowLegend)
		],'sk-span-4 sk-path-card'));

		const memSegments=[];
		if(Number.isFinite(mem.total) && mem.total>0) {
			if(usedBytes!==null) memSegments.push({ cls:'sk-seg-used', width:usedBytes/mem.total*100 });
			if(cacheBytes!==null && cacheBytes>0) memSegments.push({ cls:'sk-seg-cache', width:cacheBytes/mem.total*100 });
		}
		grid.appendChild(card('内存组成',[
			E('div',{'class':'sk-mem-head'},[
				E('p',{'class':'sk-number sk-mem-pct'}, availPct===null ? [dash] : [availPct+'%',E('span',{'class':'sk-unit'},' 可用')]),
				E('p',{'class':'sk-muted'},bytes(usedBytes)+' / '+bytes(mem.total))
			]),
			stackBar(memSegments, availPct, '内存：可用 '+(availPct===null?'未知':availPct+'%')),
			E('div',{'class':'sk-legend'},[
				swatch('sk-sw-used','已用',bytes(usedBytes)),
				swatch('sk-sw-cache','缓存',cacheBytes===null?null:bytes(cacheBytes)),
				swatch('sk-sw-free','空闲',freeBytes===null?null:bytes(freeBytes))
			])
		],'sk-span-2'));

		const chartWrap=E('div',{'class':'sk-chart-wrap'},[chart(this.samples,chartTop)]);
		if(chartTop!==null) chartWrap.appendChild(E('span',{'class':'sk-chart-max'},bytes(chartTop)+'/s'));
		grid.appendChild(card('WAN 实时流量',[
			E('p',{'class':'sk-muted'},name ? name+' · 当前页面采样，不包含历史离线数据' : '尚无可用的 WAN 接口'),
			E('div',{'class':'sk-legend sk-legend-rate'},[
				E('div',{'class':'sk-kv'},[E('span',{'class':'sk-sw sk-sw-rx','aria-hidden':'true'}),E('span',{'class':'sk-muted'},'↓ 接收'),E('strong',{},rates?bytes(rates.rx)+'/s':dash)]),
				E('div',{'class':'sk-kv'},[E('span',{'class':'sk-sw sk-sw-tx','aria-hidden':'true'}),E('span',{'class':'sk-muted'},'↑ 发送'),E('strong',{},rates?bytes(rates.tx)+'/s':dash)])
			]),
			chartWrap,
			E('p',{'class':'sk-muted sk-note'},!rates?'等待连续两次有效采样；接口切换、计数器重置或读取失败会重新采样。':'每 5 秒采样 · 纵轴上限自适应 · 窗口峰值 '+(peak?'↓ '+bytes(peak[0])+'/s · ↑ '+bytes(peak[1])+'/s':dash)+' · 非测速结果'),
			details([['累计接收',bytes(stats?.rx_bytes)],['累计发送',bytes(stats?.tx_bytes)],['数据流动',wanFlowLegend]])
		],'sk-span-2 sk-traffic-card'));

		grid.appendChild(card('上行连接',[
			details([['接口状态',!data.interfacesOK?'读取失败':wan?(wan.up?'接口已连接':'接口未连接'):'未发现 WAN'],['逻辑接口',uplinks.map(i=>i.interface).join(' / ') || wan?.interface],['协议',wan?.proto],['IPv4',addresses('ipv4-address')],['IPv6',addresses('ipv6-address')],['DNS',dns],['连接时长',duration(wan?.uptime)]]),
			E('p',{'class':'sk-muted'},'接口已连接不代表互联网可达。')
		],'sk-span-2'));

		const storeRows=[];
		if(rootUsed!==null || rootTotal!==null) storeRows.push(storageRow('/','overlay',rootUsed,rootFree,rootTotal));
		const tmpUsed=kib(s.tmp?.used), tmpFree=kib(s.tmp?.free), tmpTotal=kib(s.tmp?.total);
		if(tmpUsed!==null || tmpTotal!==null) storeRows.push(storageRow('/tmp','tmpfs',tmpUsed,tmpFree,tmpTotal));
		if(swapTotal!==null && swapTotal>0) storeRows.push(storageRow('交换区','swap',swapTotal-(swapFree||0),swapFree,swapTotal));
		grid.appendChild(card('存储',storeRows.length?storeRows:[E('p',{},'存储数据暂时不可用')],'sk-span-2'));

		/* 已连接无线终端：仅显示 iwinfo.assoclist 当前返回的 AP/AP-WDS 关联结果；
		   主机提示只补充已知名称/IP，不将租约条目当作在线设备；无 AP / 无终端与数据不可用区分展示。 */
		const wifiRows=[];
		if(!wifiOK) wifiRows.push(E('p',{'class':'sk-muted'},'无线数据暂时不可用（未安装无线组件或读取失败）。'));
		else if(wifiPartial) wifiRows.push(E('p',{'class':'sk-muted'},'部分接入点的终端列表不可用，已显示可读取部分。'));
		if(wifiOK && wifi.clients.length) {
			wifiRows.push(E('div',{'class':'sk-client-list'},wifi.clients.map(c=>{
				const hint = [c.name,c.ip].filter(Boolean).join(' · ');
				return details([
					[E('span',{'class':'sk-iface'},[E('span',{'class':'sk-dot sk-dot-up','aria-hidden':'true'}),c.mac]),[c.ssid,c.ifname].filter(Boolean).join(' · ')||'已关联'],
					['名称 / 地址',hint||null],
					['逻辑网络',c.networks.join(' / ')||null]
				]);
			})));
		}
		else if(wifiOK && !wifi.aps.length) wifiRows.push(E('p',{'class':'sk-muted'},'未配置无线接入点。'));
		else if(wifiOK && wifi.aps.length) wifiRows.push(E('p',{'class':'sk-muted'},'当前无已关联的无线终端。'));
		grid.appendChild(card('已连接无线终端',wifiRows,'sk-span-2 sk-wifi-card'));

		grid.appendChild(card('网络接口',data.interfacesOK ? data.list.filter(i=>i.interface!=='loopback').map(i=>details([
			[E('span',{'class':'sk-iface'},[E('span',{'class':'sk-dot sk-dot-'+(i.up?'up':'down'),'aria-hidden':'true'}),i.interface]),(i.up?'已连接':'未连接')+' · '+(i.l3_device||i.device||dash)],
			['地址',[...(i['ipv4-address']||[]),...(i['ipv6-address']||[])].map(a=>a.address+'/'+a.mask).join(', ')]
		])) : [E('p',{},'接口数据暂时不可用')],'sk-span-2'));

		grid.appendChild(card('系统信息',[
			details([['设备',b.model],['板型',b.board_name],['内核',b.kernel],['架构',b.system],['固件',b.release?.description]])
		],'sk-span-2'));

		grid.appendChild(card('快捷入口',[E('div',{'class':'sk-links'},[
			['网络接口','admin/network/network'],['无线网络','admin/network/wireless'],['系统设置','admin/system/system'],['系统日志','admin/status/syslog'],['原生概述','admin/status/overview']
		].map(([label,path])=>E('a',{href:L.url(path)},label)))],'sk-span-2'));

		root.appendChild(grid);
		const focused = this.root.contains(document.activeElement) ? document.activeElement.getAttribute('href') : null;
		this.root.replaceChildren(...root.childNodes);
		if(focused) Array.from(this.root.querySelectorAll('a')).find(a=>a.getAttribute('href')===focused)?.focus({preventScroll:true});
	},
	handleSaveApply:null,
	handleSave:null,
	handleReset:null
});
