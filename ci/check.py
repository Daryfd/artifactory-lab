"""One independent check per matrix job. Run from repository root."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path.cwd()
SHA = r'[a-f0-9]{64}'


def log(key):
    hw = 1 if key.startswith('task') else 2
    return Path(f'reports/HW{hw}/logs/repeat25/{key}.log').read_text()


def metadata(key):
    text = log(key)
    return json.JSONDecoder().raw_decode(text[text.index('{'):])[0]


def require(ok, condition):
    print(condition, '✓' if ok else '✗', flush=True)
    if not ok:
        raise ValueError(condition)


def evidence(key):
    text = log(key)
    print(text)
    markers = {
        'task02': ['"HEALTHY"', 'health HTTP 200', 'UI HTTP 200'],
        'task03': ['You have successfully completed the onboarding process.', 'page /ui/packages'],
        'task04': ['myapp-local was created successfully', 'myapp-local\nLocal'],
        'task05': ['HTTP 200'],
        'task07': ['HTTP 201', 'PUT myapp-local/myapp/1.0.0/'],
        'task08': ['SHA-256:', 'SHA-1:', 'MD5:', 'Uploaded: Identical'],
        'task09': ['HTTP 200', './VERSION', './main.py'],
        'task12': ['HTTP 200', '"/1.0.0"', '"/1.0.1"'],
        'task14': ['Checksum policy', 'storage HTTP 404'],
        'task15': ['myapp/1.0.0*', 'myapp-1.0.0.tar.gz'],
        'pro01': ['Найдено версий: 5', 'retention-repeat25/1.0.4/'],
        'pro02': ['PUT HTTP 201', 'Опубликовано: myapp-local/myapp/1.1.0/'],
        'pro03': ['PUT HTTP 201', 'myapp-1.1.1.tar.gz'],
        'pro04': ['developer PUT HTTP 201', 'developer DELETE HTTP 403', 'needs DELETE permission'],
        'pro06': ['cache HTTP 200', 'junit-4.13.2.jar'],
        'pro07': ['GET myapp-all/junit/', 'HTTP 200', 'virtual.jar: Zip archive'],
        'pro08': ['dev PUT HTTP 201', 'prod PUT HTTP 201', 'dev GET HTTP 200', 'prod GET HTTP 200'],
        'pro09': ['PUT HTTP 201', 'Развёрнута версия: 1.3.0', 'OK: в продуктиве версия 1.3.0'],
    }
    for marker in markers[key]:
        require(marker in text, marker)
    hashes = re.findall(SHA, text)
    if key == 'task05':
        repos = json.JSONDecoder().raw_decode(text[text.index('['):])[0]
        require(any((r['key'], r['type'], r['packageType']) == ('myapp-local', 'LOCAL', 'Generic')
                    for r in repos), 'myapp-local / LOCAL / Generic')
    if key in ('task07', 'task12'):
        obj = metadata(key)
        require(obj['repo'] == 'myapp-local' and obj['path'] == '/myapp/1.0.0/myapp-1.0.0.tar.gz'
                and int(obj['size']) > 0, 'repository, path and size')
        require(obj['checksums'] == metadata('task12' if key == 'task07' else 'task07')['checksums']
                and re.fullmatch(SHA, obj['checksums']['sha256']), 'PUT = Storage API')
    if key == 'task08':
        for value in metadata('task07')['checksums'].values():
            require(value in text, 'UI = PUT ' + value)
    if key == 'task09':
        require(re.search(r'\s'+metadata('task07')['size']+r'\s.*myapp-1\.0\.0\.tar\.gz', text), 'size = PUT')
    if key == 'task14':
        require(re.findall(r'PUT HTTP (\d+)', text) == ['201', '409', '409']
                and re.findall(r'storage HTTP (\d+)', text) == ['200', '200', '404'], 'valid, invalid, new path')
    if key == 'task15':
        require(text.count('HTTP 200') == 2 and re.findall(r'"total":(\d+)', text) == ['3', '1']
                and '["myapp/1.0.0","myapp-1.0.0.tar.gz"]' in text.split('HTTP 200')[-1], '3 results → 1 exact path')
    if key == 'pro01':
        require(text.count('DELETE HTTP 204') == 3 and re.findall('Удалено: (.*)', text)
                == ['1.0.0', '1.0.1', '1.0.2'] and json.loads(text[text.index('['):text.index(']')+1])
                == ['/1.0.3', '/1.0.4'], 'delete oldest three, retain latest two')
    if key in ('pro02', 'pro03', 'pro09'):
        require(re.search('SHA-256 совпадает: '+SHA, text), 'confirmed SHA-256 in transcript')
    if key == 'pro03':
        require(re.findall('Развёрнута версия: (.*)', text) == ['1.1.0', '1.1.1'], 'two deployments in order')
    if key == 'pro06':
        times = re.findall(r'HTTP 200 time ([\d.]+)s bytes (\d+)', text)
        require(len(times) == 2 and int(times[0][1]) > 0 and times[0][1] == times[1][1]
                and all(float(t) > 0 for t, _ in times), 'two measured downloads, equal sizes')
    if key in ('pro06', 'pro07', 'pro08'):
        require(len(hashes) >= {'pro06': 4, 'pro07': 2, 'pro08': 4}[key]
                and len(set(hashes)) == 1, 'identical SHA-256 values')
        if key == 'pro07':
            require(hashes[0] in log('pro06'), 'virtual = remote')


def run(*args, **kwargs):
    print('+', *args, flush=True)
    return subprocess.run(args, check=True, **kwargs)


def automatic(key, tmp):
    if key == 'task01':
        env = dict(os.environ, DB_PASSWORD=secrets.token_hex(24))
        run('docker', 'compose', 'config', '--quiet', env=env)
        services = run('docker', 'compose', 'config', '--services', env=env,
                       capture_output=True, text=True).stdout.split()
        require(set(services) == {'postgres', 'artifactory'}, 'Compose services ' + str(services))
    elif key in ('task06', 'task10', 'task11'):
        for v in (['1.0.0', '1.0.1'] if key == 'task11' else ['1.0.0']):
            message = 'hello from myapp' + ('' if v == '1.0.0' else ' v'+v)
            src = tmp/v
            src.mkdir()
            (src/'VERSION').write_text(v+'\n')
            (src/'main.py').write_text(f'print("{message}")\n')
            archive = tmp/f'myapp-{v}.tar.gz'
            run('tar', '-czf', archive, '-C', src, '.')
            with tarfile.open(archive) as f:
                require({x.name for x in f if x.isfile()} == {'./VERSION','./main.py'}, 'two application files')
                require(f.extractfile('./VERSION').read().decode().strip() == v, v)
                app = f.extractfile('./main.py').read().decode()
            require(run(sys.executable, '-c', app, capture_output=True, text=True).stdout.strip() == message, message)
            if key == 'task10':
                digest = hashlib.sha256(archive.read_bytes()).hexdigest()
                with archive.open('ab') as out:
                    out.write(b'corruption')
                require(hashlib.sha256(archive.read_bytes()).hexdigest() != digest, 'tampering changes SHA-256')
    elif key == 'task13':
        data = json.dumps(metadata('task12'), indent=2)
        result = run('bash', '-eo', 'pipefail', '-c', """grep '"sha256"' | sed -n '1p' | cut -d'"' -f4""",
                     input=data, capture_output=True, text=True)
        require(result.stdout.strip() == metadata('task07')['checksums']['sha256'], 'grep/cut = parsed PUT checksum')
    elif key == 'pro05':
        env = os.environ.copy()
        env.pop('ART_PASSWORD', None)
        proc = subprocess.run(['bash', ROOT/'pro02-publish/publish.sh', '1.2.0'], cwd=tmp,
                              env=env, text=True, capture_output=True)
        print(proc.stderr)
        require(proc.returncode != 0 and 'ART_PASSWORD' in proc.stderr and not list(tmp.iterdir()),
                'publish.sh refuses missing ART_PASSWORD before building')
    elif key == 'pro10':
        wf = Path('.github/workflows/publish.yml').read_text()
        require(wf == Path('pro10-ci/publish.yml').read_text(), 'submitted and active workflow match')
        # Execute only the three build steps, with no credentials.
        steps = run('ruby', '-ryaml', '-rjson', '-e',
                    'puts YAML.load_file(ARGV[0])["jobs"]["build-and-publish"]["steps"].to_json',
                    '.github/workflows/publish.yml', capture_output=True, text=True)
        build = json.loads(steps.stdout)[1:4]
        require(len(build) == 3, "three build steps")
        for step, name in zip(build,
                              ['Подготовить приложение','Упаковать артефакт','Проверить архив']):
            require(step['name'] == name, name)
            run('bash', '-euo', 'pipefail', '-c', step['run'], cwd=tmp,
                env={'PATH':os.environ['PATH'], 'GITHUB_RUN_NUMBER':os.getenv('GITHUB_RUN_NUMBER','1')})
    else:
        raise ValueError(key)


def ui_evidence(key):
    # Integrity of the reviewed screenshot plus independent transcript checks.
    expected = {
        'task03': 'd50cd200bf970512710c6f4da0ffd42ce02179aa965b1a41b23a678d5ad061d3',
        'task04': '261d0cdc658fb298b344ef3b1eb994d9e8ff1b7ce642b85abf1408851b7df608',
        'task08': '51236a2a4f0abf0811a8631fda91823fc40493675ec7d475841cb00a09b78f28',
        'task11': '29e89f9899dd0a083e79c616cb7d4db19d8a0384773b29eb6b75b287bb6f1c64',
        'pro06': '673317080b385dcd05c1dd3194342b179e31dac43c373dacee6e722af6e5ba10',
    }
    shot = next(Path('reports').glob('HW*/screenshots/repeat25/'+key+'.png'))
    require(hashlib.sha256(shot.read_bytes()).hexdigest() == expected[key], 'reviewed screenshot unchanged')
    if key == 'task11':
        text = log(key)
        require('HTTP 201' in text and '\n1.0.0\n1.0.1\n' in text and
                metadata(key)['checksums']['sha256'] in text.split('SHA-256:')[-1], 'two versions and UI checksum')
    else:
        evidence(key)


if __name__ == '__main__':
    category, key = sys.argv[1:]
    if category == 'UI':
        ui_evidence(key)
    elif category == 'Evidence':
        evidence(key)
    elif category == 'Auto':
        with tempfile.TemporaryDirectory() as tmp:
            automatic(key, Path(tmp))
    else:
        raise ValueError(category)
