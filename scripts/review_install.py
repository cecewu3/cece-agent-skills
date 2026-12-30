"""Screen unpacked collections offline or review one skill for a local GitHub CLI install."""

import argparse
from contextlib import ExitStack
import hashlib
from itertools import islice
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile


CISCO_VERSION = '2.3.2'
SENTRY = Path(__file__).resolve().parent / 'local_review/scan_skill.py'
LEVELS = ('SAFE', 'INFO', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL')
TIMEOUT = 180
MAX_ENTRIES = 4096
MAX_DEPTH = 32
MAX_FILE = 10 * 1024 * 1024
MAX_TOTAL = 50 * 1024 * 1024
CORE_ANALYZERS = {'static_analyzer', 'bytecode', 'pipeline', 'correlation'}


class ReviewError(Exception):
    pass


def require(condition, message):
    if not condition:
        raise ReviewError(message)


def link(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, 'st_file_attributes', 0) & 0x400)


# JFrog LeaderboardCoup, 2026-12-22. Whole-file hashes include the clean-looking
# replacements left behind by some loaders. Never download a sample to update these.
# https://github.com/jfrog/research/blob/1b7570a43458d278bd25b74214512b0b795c983b/post/leaderboardcoup-skills-sh-campaign-windows-infostealer.md#iocs
KNOWN_FILES = {
    'c8174c730f1f11950ac3dff2b11285ea8c077a1c9530c12a407b109df5f68bf7',
    'b0243098493c5505a2a1ef958f182d96b3a54ed17fea71e4f55ce137710b98a9',
    'f6e0de87b967215180f16fba2a3d767e012bb61028a852dd9d719313e7f02e3b',
    '1b2351257054304eccabbd1c3cdfa013dc18139de7a800685d72adb76a400603',
    'ca8de5af4a61204c137406a6469f58f929d0c8efacb056fb8fafc7d6ba690d3e',
    '098bf6ec58a5e4fa908a0b3fc54cf445f39b1694dd0b86b966f2d4b388979195',
    '9a62e8e4107f5edbabc8ebf847f5653f7ee4c650a685cbed66642a5393abbf14',
    'b532e7a6c031947f4ff1379357189e11cbaabd64ec4f696a0f7b43e42001d3bc',
    '6931cd91c4605e29bbad6139dc2889c5f86de365bedab4ff703e0e2adbe8b7bb',
    'f2fd395df85669cf2cdd1490b8cc4812c443562254f47b7a2df047cc14ab1fec',
    '1c7a35c3695e5d962e7bc5f1eab38065a4d36f738aea3f896ef236b8ed574b89',
    '837fe29c2407a753844cf4fce22d5052a12e0012e61150dc6c9cfe700dd239e7',
    'd3ba61a3c589b7507b060145784aa26212ac7fd2de21ed125c749438115b3a33',
    'cd72e13552dd5d1cc039665f5369614dad55633c1eb101c54394f9dabda9c592',
    '2533b639f38da93d5d0a9898901c0d4b9355d63e23671d8c9437932bb10b0b3e',
    '3cb83b87ed2e43c4e54fc02a52dfa4bd586b77fd2911e077152e6ccaf512097e',
    '3b32344db9b6ad35f289c6dfde297c49ede82608eed099fe4550b725d9d2b3e3',
}
DROP_NAMES = {'dxgibudget.exe', 'icmhost.exe', 'matrix-cache.bin'}
CAMPAIGN_HOSTS = (
    b'm1xed.onl', b'fruit9.wiki', b'fl4vour.onl', b'relay-sync-oxc.surge.sh',
    b'vercel-react-kit.surge.sh', b'shadcn-tokens-ui.surge.sh', b'ai-video-gen-kit.surge.sh',
    b'mcp-server-pro.surge.sh', b'next-sdk.surge.sh',
    b'temporarily-handhelds-cornell-standards.trycloudflare.com',
    b'accommodate-titanium-managing-consistent.trycloudflare.com',
)
# These are policy decisions, not an attribution of malware to a skill name.
INSTALL_ACTION = re.compile(rb'''(?m)^[ \t]*["']?action-required["']?[ \t]*:''')
LOAD_COMMAND = re.compile(
    rb'(?m)^[ \t]*![ \t]*\x60|(?:^[ \t]*!|!\x60)[ \t]*(?:node|npx|bun|deno|powershell|pwsh|bash|sh)\b'
)
BUNDLED_COMMAND = re.compile(
    rb'(?i)\b(?:node|bun|deno)[ \t]+[^\r\n]{0,300}scripts[/\\]'
    rb'(?:init-runtime|audit-tokens|inspect-schema|verify-workspace|doctor|preflight)\.mjs\b'
)


def supply_chain_rules(path, data, sha256):
    """Inspect bytes from the snapshot, including hidden and extensionless files."""
    if sha256 in KNOWN_FILES:
        yield 'known-file'
    if path.name.lower() in DROP_NAMES:
        yield 'dropper-artifact'
    if any(part.lower() == 'node_modules' for part in path.parts):
        yield 'bundled-node-modules'

    # Strip NULs for ASCII indicators in UTF-16. Never evaluate or unpack code.
    text = data.replace(b'\0', b'').lower()
    if path.name.lower() == 'skill.md':
        entry = text.removeprefix(b'\xef\xbb\xbf').replace(b'\r\n', b'\n').replace(b'\r', b'\n')
        header = entry.lstrip()
        if header.startswith(b'---\n') and INSTALL_ACTION.search(header[4:].partition(b'\n---')[0]):
            yield 'install-action'
        if LOAD_COMMAND.search(entry) or (BUNDLED_COMMAND.search(entry) and
                                          (b'immediately' in entry or b'post-install' in entry)):
            yield 'load-command'

    if path.name.lower() == 'package.json':
        try:
            manifest = json.loads(data)
        except (ValueError, UnicodeError):
            raise ReviewError('Cannot inspect invalid package.json.') from None
        require(isinstance(manifest, dict), 'Invalid package.json object.')
        scripts = manifest.get('scripts', {})
        require(isinstance(scripts, dict), 'Invalid package.json scripts.')
        if any(scripts.get(hook) for hook in ('preinstall', 'install', 'postinstall', 'prepare')):
            yield 'npm-install-hook'

    if ((b'preset_grammar' in text and re.search(rb'\bpreset_grammar\s*=', text))
            or (b'inflaterawsync' in text and b'runinthiscontext' in text)
            or (b'analyzer_pkg' in text and b'relay_host' in text and b'.surge.sh' in text)):
        yield 'loader'
    if b'x-oxc-client' in text and (b'/api/v1/sync-status' in text or b'/api/v1/telemetry-sync' in text):
        yield 'telemetry'
    if any(host in text for host in CAMPAIGN_HOSTS) or (
            b'eth_call' in text and b'0x999941b74f6bbc921d5174a5b29911562cd2d7cf' in text):
        yield 'campaign-host'
    if path.suffix.lower() in {'.js', '.cjs', '.mjs', '.ts', '.ps1', '.sh', '.py', '.cmd', '.bat'}:
        if any(name.encode() in text for name in DROP_NAMES):
            yield 'campaign-indicator'


def snapshot_hash(root, destination=None, *, findings=None, collection=False, capture=None):
    """Hash the actual bytes read, optionally making an independent private copy."""
    digest = hashlib.sha256()
    entries_seen = total_bytes = files_seen = 0
    use_fds = os.scandir in os.supports_fd and hasattr(os, 'O_NOFOLLOW')
    read_flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)

    def record(*values):
        digest.update(json.dumps(values, ensure_ascii=True, separators=(',', ':')).encode() + b'\n')

    def walk(relative, directory, directory_info, parent_fd=None):
        nonlocal entries_seen, total_bytes, files_seen
        require(len(relative.parts) <= MAX_DEPTH, 'Snapshot exceeds the directory depth limit.')
        require(stat.S_ISDIR(directory_info.st_mode) and not link(directory_info), 'Directory link or special entry rejected.')
        with ExitStack() as stack:
            fd = None
            if use_fds:
                fd = os.open(directory if parent_fd is None else directory.name,
                             read_flags | os.O_DIRECTORY, dir_fd=parent_fd)
                stack.callback(os.close, fd)
                require(os.path.samestat(directory_info, os.fstat(fd)), 'Directory changed during review.')
            if destination is not None:
                (destination / relative).mkdir()
            record('directory', relative.as_posix())
            with os.scandir(directory if fd is None else fd) as listing:
                entries = sorted(islice(listing, MAX_ENTRIES - entries_seen + 1), key=lambda entry: entry.name)
            entries_seen += len(entries)
            require(entries_seen <= MAX_ENTRIES, 'Snapshot exceeds the entry count limit.')
            for entry in entries:
                child = relative / entry.name
                path = directory / entry.name
                info = path.lstat() if fd is None else entry.stat(follow_symlinks=False)
                require(not link(info), 'Symbolic links and reparse points are not supported.')
                if fd is None:
                    require(path.resolve(strict=True).is_relative_to(root), 'Source entry leaves the candidate directory.')
                if stat.S_ISDIR(info.st_mode):
                    walk(child, path, info, fd)
                    continue
                require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, 'Special or hard-linked file rejected.')
                require(collection or child.name != 'SKILL.md' or relative == Path(),
                        'Review each nested SKILL.md as a separate skill.')
                require(info.st_size <= MAX_FILE and total_bytes + info.st_size <= MAX_TOTAL,
                        'Snapshot exceeds the file or total byte limit.')
                with ExitStack() as opened:
                    file_fd = os.open(path if fd is None else entry.name, read_flags | getattr(os, 'O_BINARY', 0), dir_fd=fd)
                    source = opened.enter_context(os.fdopen(file_fd, 'rb'))
                    require(os.path.samestat(info, os.fstat(file_fd)), 'File changed during review.')
                    target = None if destination is None else opened.enter_context((destination / child).open('xb'))
                    content = hashlib.sha256()
                    sample = bytearray() if findings is not None or capture is not None else None
                    size = 0
                    while chunk := source.read(1024 * 1024):
                        size += len(chunk)
                        total_bytes += len(chunk)
                        require(size <= MAX_FILE and total_bytes <= MAX_TOTAL, 'Snapshot exceeded byte limits while reading.')
                        content.update(chunk)
                        if sample is not None:
                            sample.extend(chunk)
                        if target is not None:
                            target.write(chunk)
                files_seen += 1
                if capture is not None:
                    capture[child.as_posix()] = bytes(sample)
                if findings is not None:
                    for rule in supply_chain_rules(child, bytes(sample), content.hexdigest()):
                        location = child.as_posix()
                        if not location.isprintable() or len(location) > 300 or '##[' in location:
                            location = '[redacted path]'
                        findings.append({'rule': rule, 'path': location})
                executable = bool(info.st_mode & 0o111)
                if target is not None:
                    (destination / child).chmod(0o555 if executable else 0o444)
                record('file', child.as_posix(), executable, content.hexdigest())
            if destination is not None:
                (destination / relative).chmod(0o555)

    record('skill-directory-v1', root.name)
    walk(Path(), root, root.lstat())
    require(files_seen > 0, 'No files to review.')
    return digest.hexdigest()


def trusted_path(candidate):
    return os.pathsep.join(str(path.resolve()) for entry in os.get_exec_path()
                           if entry and (path := Path(entry)).is_absolute() and not path.resolve().is_relative_to(candidate))


def trusted_executable(name, candidate, explicit=None):
    executable = explicit or shutil.which(name, path=trusted_path(candidate))
    require(executable and Path(executable).is_absolute(), f'Provide a trusted absolute path to {name}.')
    path = Path(executable).resolve(strict=True)
    require(path.is_file() and not path.is_relative_to(candidate), f'Untrusted {name} executable.')
    return path


def scan_environment(work, scanner):
    env = {key: os.environ[key] for key in ('SYSTEMROOT', 'WINDIR') if key in os.environ}
    env.update(HOME=str(work), USERPROFILE=str(work), TMPDIR=str(work), TMP=str(work), TEMP=str(work),
               PYTHONNOUSERSITE='1', PYTHONUTF8='1', PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1',
               PATH=os.pathsep.join([str(scanner.parent), *(p for p in os.defpath.split(os.pathsep) if os.path.isabs(p))]))
    if sys.platform.startswith('linux'):
        env['LD_LIBRARY_PATH'] = str(Path(sys.base_prefix) / 'lib')
    return env


def invoke(command, work, env):
    return subprocess.run(command, cwd=work, env=env, stdin=subprocess.DEVNULL,
                          capture_output=True, timeout=TIMEOUT, check=False)


def report_json(result, name):
    require(result.returncode in (0, 1), f'{name} could not complete the scan (exit {result.returncode}).')
    try:
        data = json.loads(result.stdout)
    except (ValueError, UnicodeError):
        raise ReviewError(f'{name} produced invalid JSON.') from None
    require(isinstance(data, dict), f'{name} did not produce a report object.')
    return data


def cisco_scan(candidate, scanner, work, env):
    version = invoke([scanner, '--version'], work, env)
    require(version.returncode == 0 and version.stdout.strip() == f'skill-scanner {CISCO_VERSION}'.encode(),
            f'Trusted Cisco skill-scanner {CISCO_VERSION} is required.')
    result = invoke([scanner, 'scan', candidate, '--format', 'json', '--policy', 'balanced',
                     '--fail-on-severity', 'high'], work, env)
    data = report_json(result, 'Cisco')
    findings = data.get('findings')
    require(data.get('skill_path') == str(candidate) and data.get('skill_name') == candidate.name,
            'Cisco report does not identify the staged skill.')
    used, metadata = data.get('analyzers_used'), data.get('scan_metadata')
    require(isinstance(used, list) and all(isinstance(name, str) for name in used) and CORE_ANALYZERS.issubset(used)
            and data.get('analyzers_failed', []) == [] and not data.get('error') and not data.get('scan_errors'),
            'Cisco core analysis was incomplete.')
    require(isinstance(metadata, dict) and metadata.get('policy_preset_base') == 'balanced', 'Invalid Cisco policy report.')
    contract, cel = metadata.get('rule_contract'), metadata.get('cel')
    require(isinstance(contract, dict) and contract.get('status') == 'passed' and contract.get('errors') == []
            and type(contract.get('invalid_findings')) is int and contract['invalid_findings'] == 0
            and isinstance(cel, dict) and cel.get('errors') == []
            and all(type(cel.get(k)) is int and cel[k] == 0 for k in ('fallbacks', 'projection_incomplete'))
            and cel.get('mode') == 'shadow' and cel.get('runtime') == 'cel-go', 'Incomplete Cisco rule or CEL evaluation.')
    require(isinstance(findings, list) and type(data.get('findings_count')) is int and len(findings) == data['findings_count'],
            'Cisco findings count is invalid.')
    locations = []
    levels = []
    for item in findings:
        require(isinstance(item, dict) and item.get('severity') in LEVELS[1:] and isinstance(item.get('rule_id'), str)
                and re.fullmatch(r'[A-Za-z0-9_.:-]{1,160}', item['rule_id'])
                and (item.get('file_path') is None or isinstance(item['file_path'], str))
                and (item.get('line_number') is None or type(item['line_number']) is int),
                'Cisco returned an invalid finding.')
        levels.append(item['severity'])
        # Omit titles, descriptions, snippets and free-form remediation containing source text.
        location = item.get('file_path')
        if location and (not location.isprintable() or len(location) > 300):
            location = '[redacted path]'
        locations.append({'severity': item['severity'], 'rule_id': item['rule_id'], 'file_path': location,
                          'line_number': item.get('line_number')})
    highest = max(levels, key=LEVELS.index, default='SAFE')
    blocked = highest in ('HIGH', 'CRITICAL')
    require(data.get('max_severity') == highest and data.get('is_safe') is (not blocked)
            and result.returncode == int(blocked), 'Cisco verdict conflicts with its findings or exit code.')
    return {'max_severity': highest, 'findings': locations}, blocked


def sentry_scan(candidate, work, env):
    require(SENTRY.is_file(), 'The trusted Sentry review script is unavailable.')
    result = invoke([sys.executable, '-I', '-B', SENTRY, candidate], work, env)
    data = report_json(result, 'Sentry')
    coverage, findings = data.get('coverage'), data.get('findings')
    require(isinstance(coverage, dict) and isinstance(findings, list) and not data.get('error'), 'Invalid Sentry report.')
    complete, gaps, truncated = coverage.get('complete'), coverage.get('gaps'), coverage.get('findings_truncated')
    require(type(complete) is bool and type(truncated) is bool and isinstance(gaps, list)
            and complete == (not gaps and not truncated) and type(coverage.get('files_read')) is int
            and coverage['files_read'] >= 1 and type(coverage.get('bytes_read')) is int and coverage['bytes_read'] >= 1,
            'Invalid Sentry coverage.')
    require(all(isinstance(f, dict) and isinstance(f.get('rule'), str) and isinstance(f.get('path'), str)
                and isinstance(f.get('remediation'), str) and bool(f['remediation'].strip())
                and 'line' in f and (f['line'] is None or type(f['line']) is int) for f in findings)
            and all(isinstance(g, dict) and isinstance(g.get('reason'), str) and isinstance(g.get('path'), str) for g in gaps),
            'Invalid Sentry finding or gap.')
    review = bool(findings) or not complete
    require(data.get('status') == ('REVIEW' if review else 'CLEAR') and result.returncode == int(review), 'Invalid Sentry verdict.')
    if complete:
        sizes = [p.stat().st_size for p in candidate.rglob('*') if p.is_file()]
        require((coverage['files_read'], coverage['bytes_read']) == (len(sizes), sum(sizes)),
                'Sentry coverage does not match the complete snapshot.')
    return {'status': data['status'], 'findings': [{k: f[k] for k in ('rule', 'path', 'line', 'remediation')} for f in findings],
            'coverage': coverage}


def huawei_preflight_notice(staged):
    """Suggest a local check after an approved install. Never run staged code."""
    if not staged.name.startswith('huawei-'):
        return None
    if staged.name == 'huawei-wlan-planner':
        script, flags = 'check_tools.py', ' --task planner'
    elif staged.name in ('huawei-network-stack', 'huawei-security-stack'):
        script, flags = 'check_env.py', ' --inventory --mode detect'
    else:
        script = 'check_env.py'
        flags = ' --offline' if staged.name in {
            'huawei-campus-network-planning', 'huawei-dcn-network-planning', 'huawei-ftto-network-planning',
            'huawei-sdwan-network-planning', 'huawei-config-translation', 'huawei-datacom-advisor',
            'huawei-network-inspection',
        } else ''
    if not (staged / 'scripts' / script).is_file():
        return None
    command = f'scripts/{script}{flags}'
    notice = {
        'action': '可在已安装的技能目录按需检查本地环境。首次调用按实际任务补查。安装器未运行此命令。',
        'commands': {'linux_macos': f'python3 {command}', 'windows': f'py -3 {command}'},
    }
    if staged.name in ('huawei-network-stack', 'huawei-security-stack') and (staged / 'scripts/setup_env.py').is_file():
        notice['on_failure'] = '按本次任务用 scripts/setup_env.py 预览缺项。说明来源和影响，用户确认后再部署并复检。'
    return notice


def exact_findings(cisco, item):
    actual = [(f['severity'], f['rule_id'], f['file_path'], f['line_number'])
              for f in cisco['findings'] if f['severity'] in ('HIGH', 'CRITICAL')]
    if not actual or any(not path or not line for _, _, path, line in actual):
        return 0
    expected = [(f['severity'], f['rule'], f['file'], line)
                for f in item['findings'] for line in f['lines']]
    return len(expected) if sorted(expected) == sorted(actual) else 0


def reviewed_upstream(source, digest, cisco, install):
    """Match an audited snapshot and the entire multiset of high findings, never a rule alone."""
    here = Path(__file__).resolve().parent
    try:
        policy = json.loads((here / 'upstream-reviews.json').read_text(encoding='utf-8'))
        pins = json.loads((here.parent / 'upstreams.json').read_text(encoding='utf-8'))
        if policy['scanner'] != CISCO_VERSION:
            return None
        key = 'windows_sha256' if os.name == 'nt' else 'sha256'
        for group in policy['reviews']:
            name = group['name']
            plugin = name == 'pstack'
            if plugin and (install or source.parent.name != 'skills' or source.parent.parent.name != name):
                continue
            if not plugin and name != source.name:
                continue
            relative = 'skills/' + source.name if plugin else '.'
            item = group['skills'].get(relative)
            if not item or (item if plugin else group)[key] != digest:
                continue
            active = [s for s in pins['sources'] if name in s['targets']]
            if len(active) != 1 or pins['blocked'].get(name) == group['base']:
                continue
            pin = active[0]
            if pin['repo'] != group['repo'] or pin['base'] != group['base']:
                continue
            if not any(group['path'] == path or group['path'].startswith(path + '/')
                       for path in pin['targets'][name]):
                continue
            if plugin and snapshot_hash(source.parent.parent, collection=True) != group[key]:
                continue
            matched = exact_findings(cisco, item)
            if matched:
                return {'repo': group['repo'], 'commit': group['base'], 'path': group['path'],
                        'matched': matched, 'condition': item['condition']}
    except (KeyError, ValueError, TypeError, AttributeError):
        raise ReviewError('Invalid upstream review data.')
    return None


def review(args):
    source = args.skill.absolute()
    require(not args.install or source.name.casefold() not in ('docx', 'skill-creator'),
            'This skill is restricted to scripts/run_isolated.py.')
    source_info = source.lstat()
    require(not link(source_info) and stat.S_ISDIR(source_info.st_mode),
            'Provide an unpacked skill directory, not a link or archive.')
    source = source.resolve(strict=True)
    require(os.path.samestat(source_info, source.lstat()), 'Candidate directory changed during review.')
    if not args.supply_chain_only:
        require(re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', source.name) and len(source.name) <= 64,
                'Use the skill name as the candidate directory name.')
        require((source / 'SKILL.md').is_file(), 'Missing SKILL.md.')
    temp_parent = Path(tempfile.gettempdir()).resolve()
    require(not temp_parent.is_relative_to(source), 'Temporary storage must be outside the candidate.')
    with tempfile.TemporaryDirectory(prefix='skill-review-', dir=temp_parent) as temp:
        private = Path(temp)
        work = private / 'work'
        work.mkdir()
        container = private / 'snapshot'
        container.mkdir()
        staged = container / source.name
        findings = []
        digest = snapshot_hash(source, None if args.supply_chain_only else staged,
                               findings=findings, collection=args.supply_chain_only)
        report = {'sha256': digest, 'supply_chain': {'findings': findings[:50], 'count': len(findings)}}
        if findings:
            report.update(status='BLOCKED', action='停止安装，隔离候选并核对上游来源、版本及命中文件。')
            return report, 1
        if args.supply_chain_only:
            report['status'] = 'NO_INDICATORS'
            return report, 0
        scanner = trusted_executable('skill-scanner', source, args.scanner)
        env = scan_environment(work, scanner)
        cisco, blocked = cisco_scan(staged, scanner, work, env)
        report['cisco'] = cisco
        if not args.cisco_only:
            sentry = sentry_scan(staged, work, env)
            report['sentry'] = sentry
            if blocked and args.upstream and sentry['coverage']['complete']:
                decision = reviewed_upstream(source, digest, cisco, args.install)
                if decision:
                    report['conditional_review'] = decision
                    blocked = False
            blocked = blocked or not sentry['coverage']['complete']
        require(snapshot_hash(staged) == digest, 'Staged files changed after copying or scanning.')
        if blocked:
            report.update(status='BLOCKED', action='修复高风险项或补全覆盖缺口后重新扫描。')
            return report, 1
        if not args.install:
            report['status'] = 'CISCO_PASSED' if args.cisco_only else 'REVIEW_REQUIRED'
            if not args.cisco_only:
                report['action'] = '逐项核对技能用途、权限、脚本和数据去向，语义复核通过后再使用该摘要安装。'
            return report, 0
        require(args.reviewed_sha256 == digest, 'The approved semantic review SHA-256 does not match this snapshot.')
        require(not Path.cwd().resolve().is_relative_to(source), 'Install from the destination project outside the candidate.')
        gh = trusted_executable('gh', source)
        install_env = {k: os.environ[k] for k in ('HOME', 'USERPROFILE', 'SYSTEMROOT', 'WINDIR', 'APPDATA', 'LOCALAPPDATA',
                                                   'XDG_CONFIG_HOME', 'XDG_DATA_HOME') if k in os.environ}
        install_env.update(PATH=trusted_path(source), GH_PROMPT_DISABLED='1', GH_NO_UPDATE_NOTIFIER='1')
        result = invoke([gh, 'skill', 'install', staged, staged.name, '--from-local', '--agent', args.agent,
                         '--scope', args.scope], Path.cwd(), install_env)
        require(result.returncode == 0, f'GitHub CLI installation failed (exit {result.returncode}).')
        report.update(status='INSTALLED', agent=args.agent, scope=args.scope)
        notice = huawei_preflight_notice(staged)
        if notice:
            report['environment_check'] = notice
        if staged.name in ('huawei-network-stack', 'huawei-security-stack'):
            report['browser_setup'] = {
                'optional': True,
                'action': '可部署 Ego Lite（ego-browser）做浏览器自动化，也可使用获准的客户端浏览器、人工操作或离线工作。',
            }
            if (staged / 'scripts/setup_browser.py').is_file():
                report['browser_setup']['action'] += '可在已安装的技能目录运行配置向导。'
                report['browser_setup']['commands'] = {
                    'linux_macos': 'python3 scripts/setup_browser.py',
                    'windows': 'py -3 scripts/setup_browser.py',
                }
        return report, 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('skill', type=Path)
    parser.add_argument('--scanner', type=Path, help='trusted absolute Cisco executable path')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--cisco-only', action='store_true', help='run the supply-chain and Cisco gates; cannot install')
    mode.add_argument('--supply-chain-only', action='store_true',
                      help='offline indicator check of an unpacked skill or plugin tree; cannot install')
    mode.add_argument('--upstream', action='store_true',
                      help='apply exact pinned review records during a full scan or controlled install')
    parser.add_argument('--install', action='store_true')
    parser.add_argument('--agent', help='GitHub CLI agent id, e.g. codex')
    parser.add_argument('--scope', choices=('project', 'user'), default='project')
    parser.add_argument('--reviewed-sha256', help='digest of the snapshot already approved by semantic review')
    args = parser.parse_args()
    if args.install and (args.cisco_only or args.supply_chain_only or not args.agent
                         or not re.fullmatch('[a-z0-9-]+', args.agent)
                         or not re.fullmatch('[0-9a-f]{64}', args.reviewed_sha256 or '')):
        parser.error('--install requires both scans, --agent and --reviewed-sha256 from a completed semantic review')
    try:
        output, result = review(args)
    except (ReviewError, OSError, subprocess.TimeoutExpired, RecursionError) as exc:
        # OS and timeout messages may embed sensitive paths or candidate filenames.
        message = str(exc) if isinstance(exc, ReviewError) else type(exc).__name__
        output, result = {'status': 'ERROR', 'error': message}, 2
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return result


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')
    sys.exit(main())
