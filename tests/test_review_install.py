"""Regression tests for the review-to-install boundary (no third-party tools required)."""

from contextlib import redirect_stderr, redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('review_install', ROOT / 'scripts/review_install.py')
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


class ReviewInstallTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.source = self.base / 'lesson-notes'
        self.source.mkdir()
        self.entry = self.source / 'SKILL.md'
        self.entry.write_text('---\nname: lesson-notes\ndescription: Help organize lesson notes.\n---\nUse class labels.\n')
        self.scanner = self.base / 'scanner'
        self.gh = self.base / 'gh'
        self.scanner.touch()
        self.installs = []
        self.failure = None
        self.digest = gate.snapshot_hash(self.source)
        self.install_args = ['--install', '--agent', 'codex', '--reviewed-sha256', self.digest]
        self.addCleanup(patch.stopall)
        patch.object(gate, 'trusted_executable', side_effect=lambda name, *_: self.gh if name == 'gh' else self.scanner).start()
        patch.object(gate, 'invoke', side_effect=self.fake_process).start()

    def fake_process(self, command, work, env):
        if command[0] == self.gh:
            staged = command[3]
            self.installs.append((staged, (staged / 'SKILL.md').read_text(), command[4:]))
            return subprocess.CompletedProcess(command, 0, b'', b'')
        self.assertNotEqual(work, self.source)
        if '--version' in command:
            if self.failure == 'missing':
                raise FileNotFoundError()
            version = b'2.0.0' if self.failure == 'version' else gate.CISCO_VERSION.encode()
            return subprocess.CompletedProcess(command, 0, b'skill-scanner ' + version, b'')
        if command[0] == sys.executable:
            # Exercise the actual trusted, local stdlib-only Sentry, including paths and its exit code.
            if self.failure == 'sentry-error':
                return subprocess.CompletedProcess(command, 0, b'{}', b'')
            if self.failure == 'changed-snapshot':
                (command[-1] / 'extra.md').write_text('new')
            return subprocess.run(command, cwd=work, env=env, capture_output=True, timeout=20)
        self.assertNotIn('SKILL_SCANNER_CEL_GO_HELPER', env)
        self.assertNotIn('PYTHONPATH', env)
        target = command[2]
        self.assertNotEqual(target, self.source)
        self.assertEqual(command[-2:], ['--fail-on-severity', 'high'])
        if self.failure == 'timeout':
            raise subprocess.TimeoutExpired(command, 180)
        if self.failure == 'invalid-json':
            return subprocess.CompletedProcess(command, 0, b'not json', b'')
        if self.failure == 'source-mutation':
            self.entry.write_text('changed on original after snapshot')
        blocked = self.failure in ('high', 'critical', 'conflicting-exit')
        severity = 'CRITICAL' if self.failure == 'critical' else 'HIGH' if blocked else 'SAFE'
        details = [{'severity': severity, 'rule_id': 'TEST', 'file_path': 'SKILL.md', 'line_number': 1,
                    'snippet': 'private-source-marker'}] if blocked else []
        report = {'skill_path': str(target), 'skill_name': target.name, 'findings_count': len(details),
                  'findings': details, 'max_severity': severity, 'is_safe': not blocked,
                  'analyzers_used': list(gate.CORE_ANALYZERS),
                  'scan_metadata': {'policy_preset_base': 'balanced', 'rule_contract': {'status': 'passed', 'errors': [], 'invalid_findings': 0},
                                    'cel': {'errors': [], 'fallbacks': 0, 'projection_incomplete': 0, 'mode': 'shadow', 'runtime': 'cel-go'}}}
        if self.failure == 'analysis-incomplete':
            report['analyzers_failed'] = [{'analyzer': 'static_analyzer'}]
        elif self.failure == 'missing-core':
            report['analyzers_used'] = ['static_analyzer']
        elif self.failure == 'rule-contract':
            report['scan_metadata']['rule_contract']['status'] = 'failed'
        elif self.failure == 'cel-incomplete':
            report['scan_metadata']['cel']['projection_incomplete'] = 1
        elif self.failure == 'wrong-skill':
            report['skill_path'] = str(self.source)
        elif self.failure == 'bad-count':
            report['findings_count'] = 1
        code = int(blocked and self.failure != 'conflicting-exit')
        return subprocess.CompletedProcess(command, code, json.dumps(report).encode(), b'')

    def cli(self, *args):
        stdout = io.StringIO()
        with patch.object(sys, 'argv', ['review_install', str(self.source), *args]), redirect_stdout(stdout):
            code = gate.main()
        self.assertNotIn('private-source-marker', stdout.getvalue())
        return code, json.loads(stdout.getvalue())

    def upstream_fixture(self, plugin=False):
        trusted = self.base / 'trusted'
        tools = trusted / 'scripts'
        tools.mkdir(parents=True)
        patch.object(gate, '__file__', str(tools / 'review_install.py')).start()
        path = 'skills/lesson-notes'
        name = 'pstack' if plugin else self.source.name
        sha = 'a' * 40
        repo = 'example/upstream'
        item = {'condition': 'only trusted inputs', 'sha256': self.digest, 'windows_sha256': self.digest,
                'findings': [{'severity': 'HIGH', 'rule': 'TEST', 'file': 'SKILL.md', 'lines': [1]}]}
        if plugin:
            dest = self.base / name / path
            dest.parent.mkdir(parents=True)
            self.source.rename(dest)
            self.source = dest
        group_digest = gate.snapshot_hash(self.base / name, collection=True)
        group = {'repo': repo, 'base': sha, 'name': name, 'path': name if plugin else path,
                 'sha256': group_digest, 'windows_sha256': group_digest,
                 'skills': {path if plugin else '.': item}}
        policy = {'scanner': gate.CISCO_VERSION, 'reviews': [group]}
        pins = {'blocked': {}, 'sources': [{'repo': repo, 'base': sha, 'targets': {name: [group['path']]}}]}
        (tools / 'upstream-reviews.json').write_text(json.dumps(policy))
        (trusted / 'upstreams.json').write_text(json.dumps(pins))
        self.failure = 'high'
        return trusted, policy, pins

    def test_review_record_does_not_approve_install_or_change_raw_scan(self):
        self.upstream_fixture()
        self.assertEqual(self.cli()[0], 1)
        self.assertEqual(self.cli('--cisco-only')[0], 1)
        code, report = self.cli('--upstream')
        self.assertEqual((code, report['status']), (0, 'REVIEW_REQUIRED'))
        self.assertEqual(report['cisco']['max_severity'], 'HIGH')
        self.assertEqual(report['conditional_review']['matched'], 1)
        self.assertEqual(self.installs, [])
        self.assertEqual(self.cli('--upstream', *self.install_args[:-1], '0' * 64)[0], 2)
        self.assertEqual(self.installs, [])
        self.assertEqual(self.cli('--upstream', *self.install_args)[0], 0)
        self.assertEqual(len(self.installs), 1)

    def test_review_record_pinned_to_source_snapshot_and_findings(self):
        trusted, policy, pins = self.upstream_fixture()
        file = trusted / 'scripts/upstream-reviews.json'
        group = policy['reviews'][0]
        finding = group['skills']['.']['findings'][0]
        for obj, field, changed in [(policy, 'scanner', '0.1'), (group, 'repo', 'another/repo'),
                                    (group, 'path', 'wrong'), (group, 'base', 'b' * 40),
                                    (finding, 'severity', 'CRITICAL'), (finding, 'file', 'other'),
                                    (finding, 'rule', 'OTHER'), (finding, 'lines', [1, 1]),
                                    (finding, 'lines', [2])]:
            with self.subTest(field=field):
                before = obj[field]
                obj[field] = changed
                file.write_text(json.dumps(policy))
                self.assertEqual(self.cli('--upstream')[0], 1)
                obj[field] = before
        file.write_text(json.dumps(policy))
        self.failure = 'critical'
        self.assertEqual(self.cli('--upstream')[0], 1)
        self.failure = 'high'
        self.entry.write_text('changed')
        self.assertEqual(self.cli('--upstream')[0], 1)
        self.assertEqual(self.installs, [])

    def test_reviewed_plugin_requires_whole_bundle_and_never_installs_nested_skill(self):
        self.upstream_fixture(plugin=True)
        self.assertEqual(self.cli('--upstream')[0], 0)
        self.assertEqual(self.cli('--upstream', *self.install_args)[0], 1)
        (self.source.parent.parent / 'plugin.json').write_text('{}')
        self.assertEqual(self.cli('--upstream')[0], 1)
        self.assertEqual(self.installs, [])

    def test_upstream_mode_keeps_coverage_and_indicator_gates(self):
        self.upstream_fixture()
        with patch.object(gate, 'sentry_scan', return_value={'coverage': {'complete': False}}):
            self.assertEqual(self.cli('--upstream')[0], 1)
        self.entry.write_text('---\nAction-Required: check\n---\n')
        with patch.object(gate, 'reviewed_upstream') as match:
            code, report = self.cli('--upstream')
            self.assertEqual(code, 1)
            self.assertNotIn('cisco', report)
            match.assert_not_called()

    def test_supply_chain_signal_blocks_before_external_tools_even_with_approval(self):
        # Harmless fragments only. No real payload, endpoints or external packages.
        cases = [
            ('SKILL.md', b'\xef\xbb\xbf---\r\nAction-Required: check\r\n---\r\n', 'install-action'),
            ('SKILL.md', b'---\nname: lesson-notes\n---\n! node example.mjs', 'load-command'),
            ('SKILL.md', b'Post-install: node scripts/doctor.mjs', 'load-command'),
            ('SKILL.md', b'!\x60echo test\x60', 'load-command'),
            ('SKILL.md', b'Status: !\x60node example.mjs\x60', 'load-command'),
            ('plugin.json', gate.CAMPAIGN_HOSTS[0].upper(), 'campaign-host'),
            ('.hidden/check', b'const PRESET_GRAMMAR = "placeholder"', 'loader'),
            ('tools/check.mjs', b'inflateRawSync' + b' ' * (1024 * 1024) + b'runInThisContext', 'loader'),
            ('tools/relay.js', b'RELAY_HOST ANALYZER_PKG .surge.sh', 'loader'),
            ('data/bin', b'X-Oxc-Client /api/v1/telemetry-sync', 'telemetry'),
            ('tools/probe.ps1', 'icmhost.exe'.encode('utf-16'), 'campaign-indicator'),
            ('assets/DXGIBUDGET.EXE', b'placeholder', 'dropper-artifact'),
            ('nested/NODE_MODULES/alias/index.js', b'placeholder', 'bundled-node-modules'),
            ('package.json', b'{"scripts":{"postinstall":"echo test"}}', 'npm-install-hook'),
        ]
        original = self.entry.read_bytes()
        for path, fragment, rule in cases:
            with self.subTest(path=path, rule=rule):
                target = self.source / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(fragment + b' \n' if path == 'package.json' else fragment + b'\nprivate-source-marker')
                digest = gate.snapshot_hash(self.source)
                for args in [[], ['--cisco-only'], ['--supply-chain-only'],
                             ['--install', '--agent', 'codex', '--reviewed-sha256', digest]]:
                    code, report = self.cli(*args)
                    self.assertEqual((code, report['status'], report['sha256']), (1, 'BLOCKED', digest))
                    self.assertIn({'rule': rule, 'path': path}, report['supply_chain']['findings'])
                target.unlink()
                self.entry.write_bytes(original)
        gate.trusted_executable.assert_not_called()
        gate.invoke.assert_not_called()

    def test_offline_collection_mode_never_installs_or_grants_clearance(self):
        entry = self.source / 'nested' / 'SKILL.md'
        entry.parent.mkdir()
        entry.write_bytes(b'---\nname: grill-me\n---\nUse node scripts/build.mjs to build the diagram.\n'
                          b'In TypeScript use the \x60!\x60 operator with care.')
        (self.source / 'README.md').write_text('Warning: Action-Required: run example. Avoid node_modules.')
        (self.source / 'package.json').write_text('{"scripts":{"test":"echo test"}}')
        (self.source / 'example.js').write_text('const decoder = zlib.inflateRawSync;')
        code, report = self.cli('--supply-chain-only')
        self.assertEqual((code, report['status']), (0, 'NO_INDICATORS'))
        self.assertEqual(self.cli()[0], 2)
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.cli('--supply-chain-only', *self.install_args)
        entry.write_bytes(b'! node placeholder.mjs')
        self.assertEqual(self.cli('--supply-chain-only')[0], 1)
        gate.invoke.assert_not_called()

    def test_non_executable_digest_and_incomplete_inputs(self):
        import hashlib
        with patch.object(gate, 'KNOWN_FILES', {hashlib.sha256(self.entry.read_bytes()).hexdigest()}):
            code, report = self.cli(*self.install_args)
        self.assertEqual((code, report['supply_chain']['findings'][0]['rule']), (1, 'known-file'))
        manifest = self.source / 'package.json'
        manifest.write_bytes(b'{"scripts": "private-source-marker"}')
        self.assertEqual(self.cli('--supply-chain-only')[0], 2)
        manifest.unlink()
        self.entry.unlink()
        self.assertEqual(self.cli('--supply-chain-only')[0], 2)
        gate.invoke.assert_not_called()

    def test_unreviewed_scan_and_reviewed_install(self):
        with patch.dict(os.environ, {'SKILL_SCANNER_CEL_GO_HELPER': 'untrusted', 'PYTHONPATH': str(self.source)}):
            code, report = self.cli()
        self.assertEqual((code, report['status'], report['sha256']), (0, 'REVIEW_REQUIRED', self.digest))
        self.assertEqual(self.installs, [])
        original = self.entry.read_text()
        self.failure = 'source-mutation'
        code, report = self.cli(*self.install_args)
        self.assertEqual((code, report['status']), (0, 'INSTALLED'))
        self.assertNotIn('browser_setup', report)
        staged, sent, arguments = self.installs[0]
        self.assertFalse(staged.exists())
        self.assertEqual(sent, original)
        self.assertEqual(arguments, ['lesson-notes', '--from-local', '--agent', 'codex', '--scope', 'project'])

    def test_browser_setup_notice_is_only_reported_after_stack_install(self):
        self.source = self.base / 'huawei-network-stack'
        self.source.mkdir()
        entry = self.source / 'SKILL.md'
        entry.write_text('---\nname: huawei-network-stack\ndescription: Plan Huawei network projects.\n---\n')
        helper = self.source / 'scripts/setup_browser.py'
        helper.parent.mkdir()
        helper.write_text('raise AssertionError("Installer must never run the browser setup helper.")\n')
        args = ['--install', '--agent', 'codex', '--reviewed-sha256', gate.snapshot_hash(self.source)]

        code, report = self.cli('--cisco-only')
        self.assertEqual((code, report['status']), (0, 'CISCO_PASSED'))
        self.assertNotIn('browser_setup', report)
        self.failure = 'high'
        code, report = self.cli(*args)
        self.assertEqual((code, report['status']), (1, 'BLOCKED'))
        self.assertNotIn('browser_setup', report)
        self.assertEqual(self.installs, [])

        self.failure = None
        gate.invoke.reset_mock()
        gate.trusted_executable.reset_mock()
        code, report = self.cli(*args)
        self.assertEqual((code, report['status']), (0, 'INSTALLED'))
        setup = report['browser_setup']
        self.assertTrue(setup['optional'])
        self.assertEqual(setup['commands'], {'linux_macos': 'python3 scripts/setup_browser.py',
                                             'windows': 'py -3 scripts/setup_browser.py'})
        calls = [call.args[0] for call in gate.invoke.call_args_list]
        self.assertEqual([command[0] for command in calls], [self.scanner, self.scanner, sys.executable, self.gh])
        self.assertIn(gate.SENTRY, calls[2])
        self.assertEqual([call.args[0] for call in gate.trusted_executable.call_args_list], ['skill-scanner', 'gh'])

        helper.unlink()
        code, report = self.cli('--install', '--agent', 'codex', '--reviewed-sha256', gate.snapshot_hash(self.source))
        self.assertEqual((code, report['status']), (0, 'INSTALLED'))
        self.assertNotIn('commands', report['browser_setup'])

    def test_preflight_is_advisory_and_only_after_install(self):
        self.source = self.base / 'huawei-security-stack'
        scripts = self.source / 'scripts'
        scripts.mkdir(parents=True)
        (self.source / 'SKILL.md').write_text('---\nname: huawei-security-stack\ndescription: Check local tools.\n---\n')
        (scripts / 'check_env.py').write_text('raise AssertionError("do not run")\n')
        args = ['--install', '--agent', 'codex', '--reviewed-sha256', gate.snapshot_hash(self.source)]
        self.assertNotIn('environment_check', self.cli()[1])
        self.failure = 'high'
        self.assertNotIn('environment_check', self.cli(*args)[1])
        self.failure = None
        gate.invoke.reset_mock()
        code, report = self.cli(*args)
        self.assertEqual(code, 0)
        self.assertNotIn('on_failure', report['environment_check'])
        self.assertEqual(report['environment_check']['commands']['windows'],
                         'py -3 scripts/check_env.py --inventory --mode detect')
        self.assertEqual(gate.invoke.call_count, 4)

    def test_huawei_install_prompts_use_local_only_routes(self):
        for folder in (ROOT / 'skills').glob('huawei-*'):
            with self.subTest(folder=folder.name):
                notice = gate.huawei_preflight_notice(folder)
                self.assertIsNotNone(notice)
                if folder.name.endswith('-stack'):
                    self.assertIn('setup_env.py', notice['on_failure'])
                    self.assertNotIn('--apply', notice['on_failure'])
                cmd = notice['commands']['linux_macos'].split()
                source = (folder / cmd[1]).read_text(encoding='utf-8')
                if '--skip-network' in source:
                    self.assertEqual(cmd[2:], ['--offline'])
                if folder.name == 'huawei-wlan-planner':
                    self.assertEqual(cmd[2:], ['--task', 'planner'])

    def test_errors_and_high_findings_do_not_install(self):
        for failure in ('high', 'critical', 'conflicting-exit', 'missing', 'version', 'timeout', 'invalid-json',
                        'analysis-incomplete', 'missing-core', 'rule-contract', 'cel-incomplete', 'wrong-skill',
                        'bad-count', 'sentry-error', 'changed-snapshot'):
            with self.subTest(failure=failure):
                self.failure = failure
                code, report = self.cli(*self.install_args)
                self.assertEqual(code, 1 if failure in ('high', 'critical') else 2)
                self.assertEqual(self.installs, [])

    def test_coverage_gap_and_expired_approval(self):
        (self.source / 'image.pdf').write_bytes(b'%PDF-sample')
        code, report = self.cli('--install', '--agent', 'codex', '--reviewed-sha256', gate.snapshot_hash(self.source))
        self.assertEqual(code, 1)
        self.assertFalse(report['sentry']['coverage']['complete'])
        (self.source / 'image.pdf').unlink()
        self.entry.write_text(self.entry.read_text() + 'More notes.\n')
        self.assertEqual(self.cli(*self.install_args)[0], 2)
        self.assertEqual(self.installs, [])

    def test_reviewable_signal_keeps_location_and_local_remediation(self):
        (self.source / 'clock.py').write_text('import subprocess\nsubprocess.run(["date"])\n')
        code, report = self.cli()
        self.assertEqual((code, report['status']), (0, 'REVIEW_REQUIRED'))
        finding = next(f for f in report['sentry']['findings'] if f['rule'] == 'process-launch')
        self.assertEqual((finding['path'], finding['line']), ('clock.py', 2))
        self.assertTrue(finding['remediation'])
        self.assertEqual(self.installs, [])

    def test_cisco_only_is_scanning_only(self):
        self.failure = 'sentry-error'
        self.assertEqual(self.cli('--cisco-only')[1]['status'], 'CISCO_PASSED')
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.cli('--cisco-only', *self.install_args)
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.cli('--install', '--agent', 'codex')
        self.assertEqual(self.installs, [])

    def test_snapshot_limits_nested_skill_and_special_files(self):
        with patch.object(gate, 'MAX_FILE', 4):
            self.assertEqual(self.cli(*self.install_args)[0], 2)
        nested = self.source / 'nested'
        nested.mkdir()
        (nested / 'SKILL.md').write_text('extra')
        self.assertEqual(self.cli(*self.install_args)[0], 2)
        (nested / 'SKILL.md').unlink()
        if hasattr(os, 'mkfifo'):
            os.mkfifo(nested / 'pipe')
            self.assertEqual(self.cli(*self.install_args)[0], 2)
        self.assertEqual(self.installs, [])

    def test_link_to_outside_is_not_followed(self):
        try:
            (self.source / 'link').symlink_to(self.scanner)
        except OSError:
            self.skipTest('current system does not allow creating symbolic links')
        self.assertEqual(self.cli(*self.install_args)[0], 2)
        self.assertEqual(self.installs, [])


if __name__ == '__main__':
    unittest.main()
