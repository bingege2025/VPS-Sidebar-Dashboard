const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');

function loadAnalytics() {
  const store = {};
  const sent = [];
  const context = {
    console,
    crypto: { randomUUID: () => 'test-client-id' },
    fetch: async (url, options) => {
      sent.push({ url, body: JSON.parse(options.body) });
      return { json: async () => ({ validationMessages: [] }) };
    },
    chrome: {
      runtime: {
        getManifest() {
          return { version: '1.6.6' };
        }
      },
      storage: {
        local: {
          get(keys, callback) {
            if (Array.isArray(keys)) {
              const out = {};
              keys.forEach(key => { if (key in store) out[key] = store[key]; });
              callback(out);
              return;
            }
            callback(keys in store ? { [keys]: store[keys] } : {});
          },
          set(value, callback) {
            Object.assign(store, value);
            if (callback) callback();
          }
        }
      }
    }
  };
  vm.createContext(context);
  const analyticsPath = path.join(__dirname, '..', 'analytics.js');
  vm.runInContext(fs.readFileSync(analyticsPath, 'utf8'), context, { filename: analyticsPath });
  return { Analytics: context.Analytics, sent };
}

async function run() {
  const { Analytics, sent } = loadAnalytics();

  await Analytics.setupBlocker('ec2', 'credentials_not_found');
  assert.strictEqual(sent[0].body.events[0].name, 'setup_blocker');
  assert.strictEqual(sent[0].body.events[0].params.provider, 'aws_ec2');
  assert.strictEqual(sent[0].body.events[0].params.reason, 'credentials_not_found');
  assert.strictEqual(sent[0].body.events[0].params.app_version, '1.6.6');
  assert.strictEqual(sent[0].body.events[0].params.app_session_id, 'test-client-id');
  assert.strictEqual(sent[0].body.events[0].params.event_seq, 1);
  assert.strictEqual('apiUrl' in sent[0].body.events[0].params, false);
  assert.strictEqual('apiKey' in sent[0].body.events[0].params, false);

  await Analytics.setupBlocker('unknown-panel', 'typed free text should not pass through');
  assert.strictEqual(sent[1].body.events[0].params.provider, 'unknown');
  assert.strictEqual(sent[1].body.events[0].params.reason, 'other');
  assert.strictEqual(sent[1].body.events[0].params.event_seq, 2);

  await Analytics.connectionTestFailed('solusvm', 'CORS blocked by access-control-allow-origin');
  assert.strictEqual(sent[2].body.events[0].name, 'connection_test_failed');
  assert.strictEqual(sent[2].body.events[0].params.provider, 'solusvm_v1');
  assert.strictEqual(sent[2].body.events[0].params.error_type, 'cors');
  assert.strictEqual('error_summary' in sent[2].body.events[0].params, false);

  await Analytics.configurationStarted('ec2', 'add_button');
  assert.strictEqual(sent[3].body.events[0].name, 'configuration_started');
  assert.strictEqual(sent[3].body.events[0].params.provider, 'aws_ec2');
  assert.strictEqual(sent[3].body.events[0].params.entry_source, 'add_button');

  await Analytics.configurationStarted('ec2', 'typed-source');
  assert.strictEqual(sent[4].body.events[0].params.entry_source, 'unknown');

  await Analytics.connectionTestStarted('racknerd_ctrl');
  assert.strictEqual(sent[5].body.events[0].name, 'connection_test_started');
  assert.strictEqual(sent[5].body.events[0].params.provider, 'racknerd_ctrl');

  await Analytics.connectionFailureReported(
    'virtualizor',
    '401 from https://panel.example.com/api.php?api_key=SHORTKEY&token=abc123 host node1.example.com ip 23.238.8.144 Bearer ' +
      'sk_' + 'test_123456789012345678901234 password:secret'
  );
  const reportParams = sent[6].body.events[0].params;
  assert.strictEqual(sent[6].body.events[0].name, 'connection_failure_reported');
  assert.strictEqual(reportParams.provider, 'virtualizor');
  assert.strictEqual(reportParams.error_type, 'authentication');
  assert.strictEqual(reportParams.diagnostic_type, 'connection_test_failure');
  assert.strictEqual('apiUrl' in reportParams, false);
  assert.strictEqual('apiKey' in reportParams, false);
  assert.strictEqual('token' in reportParams, false);
  assert.strictEqual('hostname' in reportParams, false);
  assert.strictEqual('url' in reportParams, false);
  assert.ok(reportParams.error_summary.includes('[url]'));
  assert.ok(reportParams.error_summary.includes('[host]'));
  assert.ok(reportParams.error_summary.includes('[ip]'));
  assert.ok(reportParams.error_summary.includes('[redacted]'));
  assert.ok(!reportParams.error_summary.includes('panel.example.com'));
  assert.ok(!reportParams.error_summary.includes('node1.example.com'));
  assert.ok(!reportParams.error_summary.includes('23.238.8.144'));
  assert.ok(!reportParams.error_summary.includes('SHORTKEY'));
  assert.ok(!reportParams.error_summary.includes('abc123'));
  assert.ok(!reportParams.error_summary.includes('sk_test'));
  assert.ok(!reportParams.error_summary.includes('secret'));

  console.log('analytics-setup-blocker tests passed');
}

run().catch(err => {
  console.error(err);
  process.exit(1);
});
