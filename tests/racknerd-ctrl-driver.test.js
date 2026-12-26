const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');

function jsonResponse(status, body) {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => JSON.stringify(body)
  };
}

function loadBackground(fetchImpl) {
  const context = {
    console,
    URL,
    URLSearchParams,
    TextEncoder,
    crypto: globalThis.crypto,
    setTimeout,
    clearTimeout,
    AbortController,
    Date,
    fetch: fetchImpl,
    importScripts(...files) {
      for (const f of files) {
        const p = path.join(__dirname, '..', f);
        vm.runInContext(fs.readFileSync(p, 'utf8'), context, { filename: p });
      }
    },
    chrome: {
      runtime: { onMessage: { addListener() {} } },
      storage: {
        local: {
          get(_keys, callback) { callback({ servers: [], currentServerId: null }); },
          set(_value, callback) { if (callback) callback(); },
          remove(_keys, callback) { if (callback) callback(); }
        }
      }
    }
  };
  vm.createContext(context);
  const backgroundPath = path.join(__dirname, '..', 'background.js');
  vm.runInContext(fs.readFileSync(backgroundPath, 'utf8'), context, { filename: backgroundPath });
  return context;
}

async function testInfoUsesDefaultEndpointAndJson() {
  const calls = [];
  const context = loadBackground(async (url, options) => {
    calls.push({ url, options, body: options.body.toString() });
    return jsonResponse(200, {
      status: 'success',
      hostname: 'rn-vps',
      ipaddress: '203.0.113.10',
      os: 'Debian 12',
      template: 'debian-12',
      vmstat: 'online',
      mem: '1073741824,536870912,536870912,50',
      hdd: '21474836480,10737418240,10737418240,50',
      bw: '2199023255552,1099511627776,1099511627776,50'
    });
  });

  const result = await context.testConnection({
    panel_type: 'racknerd_ctrl',
    apiUrl: '',
    apiKey: 'key-test',
    apiHash: 'hash-test'
  });

  assert.strictEqual(calls.length, 1);
  assert.strictEqual(calls[0].url, 'https://ctrl.racknerd.com/api/client/command.php');
  assert.strictEqual(calls[0].options.method, 'POST');
  const params = new URLSearchParams(calls[0].body);
  assert.strictEqual(params.get('key'), 'key-test');
  assert.strictEqual(params.get('hash'), 'hash-test');
  assert.strictEqual(params.get('action'), 'info');
  assert.strictEqual(params.get('status'), 'true');
  assert.strictEqual(result.hostname, 'rn-vps');
  assert.strictEqual(result.ipaddress, '203.0.113.10');
  assert.strictEqual(result.vmstat, 'online');
  assert.strictEqual(result.mem, '536870912,1073741824,1073741824,50');
  assert.strictEqual(result.hdd, '10737418240,21474836480,21474836480,50');
  assert.strictEqual(result.bw, '1099511627776,2199023255552,2199023255552,50');
}

async function testActionAndErrorHandling() {
  const calls = [];
  const context = loadBackground(async (_url, options) => {
    calls.push(options.body.toString());
    const params = new URLSearchParams(options.body.toString());
    if (params.get('action') === 'reboot') {
      return jsonResponse(200, { status: 'success', statusmsg: 'rebooted' });
    }
    return jsonResponse(200, { status: 'error', statusmsg: 'Invalid key or hash' });
  });

  const reboot = await context.callRackNerdCtrl('reboot', {}, {
    panel_type: 'racknerd_ctrl',
    apiUrl: 'ctrl.racknerd.com',
    apiKey: 'key-test',
    apiHash: 'hash-test'
  });

  assert.strictEqual(reboot.status, 'success');
  assert.strictEqual(new URLSearchParams(calls[0]).get('action'), 'reboot');

  await assert.rejects(
    () => context.callRackNerdCtrl('status', {}, {
      panel_type: 'racknerd_ctrl',
      apiUrl: 'https://ctrl.racknerd.com/api/client/command.php',
      apiKey: 'bad-key',
      apiHash: 'bad-hash'
    }),
    /Invalid key or hash/
  );
}

async function testXmlResponseHandling() {
  const context = loadBackground(async (_url, options) => {
    const params = new URLSearchParams(options.body.toString());
    if (params.get('action') === 'info') {
      return {
        ok: true,
        status: 200,
        text: async () => '<?xml version="1.0" encoding="UTF-8"?><ctrl><status>success</status><statusmsg></statusmsg><hostname>rn-node1</hostname><ipaddress>198.51.100.22</ipaddress><vmstat>online</vmstat><mem>2147483648,1073741824,1073741824,50</mem><hdd>42949672960,21474836480,21474836480,50</hdd><bw>4398046511104,2199023255552,2199023255552,50</bw></ctrl>'
      };
    }
    return {
      ok: true,
      status: 200,
      text: async () => '<?xml version="1.0" encoding="UTF-8"?><ctrl><status>error</status><statusmsg>Invalid key or hash</statusmsg></ctrl>'
    };
  });

  const info = await context.testConnection({
    panel_type: 'racknerd_ctrl',
    apiUrl: 'https://ctrl.racknerd.com/api/client/command.php',
    apiKey: 'rn-key',
    apiHash: 'rn-hash'
  });

  assert.strictEqual(info.hostname, 'rn-node1');
  assert.strictEqual(info.ipaddress, '198.51.100.22');
  assert.strictEqual(info.vmstat, 'online');
  assert.strictEqual(info.mem, '1073741824,2147483648,2147483648,50');

  await assert.rejects(
    () => context.callRackNerdCtrl('reboot', {}, {
      panel_type: 'racknerd_ctrl',
      apiUrl: 'https://ctrl.racknerd.com/api/client/command.php',
      apiKey: 'wrong-key',
      apiHash: 'wrong-hash'
    }),
    /Invalid key or hash/
  );
}

async function run() {
  await testInfoUsesDefaultEndpointAndJson();
  await testActionAndErrorHandling();
  await testXmlResponseHandling();
  console.log('racknerd-ctrl-driver tests passed');
}

run().catch(err => {
  console.error(err);
  process.exit(1);
});
