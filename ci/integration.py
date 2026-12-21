"""Black-box checks for one disposable GitHub-hosted Compose project."""
import base64
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile

if os.getenv('LAB_HOST') != 'github-hosted' or os.getenv('GITHUB_ACTIONS') != 'true':
    raise SystemExit('Requires the disposable hosted runner')

ROOT = Path.cwd()
WORK = Path(os.environ['WORK'])
ID = sys.argv[1]
TAG = os.environ['COMPOSE_PROJECT_NAME']
BASE = 'http://127.0.0.1:18081/artifactory'
ADMIN = (WORK/'admin').read_text()
DEV = (WORK/'developer').read_text()
MAIN = 'myapp-' + TAG
REMOTE = 'central-' + TAG
JAR = 'junit/junit/4.13.2/junit-4.13.2.jar'
# Independently recorded in the local repeat25 cache.
JAR_SHA = '8e495b634469d64fb8acfa3495a065cbacc8a0fff55ce1e31007be4c16dc57d3'
EVENTS = []
ENV = dict(os.environ, ART_URL=BASE, ART_PASSWORD=ADMIN, ART_REPO=MAIN)
for value in (ADMIN, DEV):
    print('::add-mask::'+value, flush=True)


def record(**data):
    EVENTS.append(data)
    print(json.dumps(data, ensure_ascii=False), flush=True)


def check(condition, label):
    record(condition=label, matched=bool(condition))
    if not condition:
        raise AssertionError(label)


class UnexpectedStatus(AssertionError):
    def __init__(self, method, path, status, expected):
        self.status = status
        super().__init__(f'{method} {path}: HTTP {status}, expected {expected}')


def request(path, method='GET', data=None, expected=200, user='admin', content='application/octet-stream'):
    auth = user+':'+(DEV if user == 'developer' else ADMIN)
    headers = {'Authorization':'Basic '+base64.b64encode(auth.encode()).decode(), 'Content-Type':content}
    conn = http.client.HTTPConnection('127.0.0.1', 18081, timeout=75)
    started = time.monotonic()
    try:
        conn.request(method, '/artifactory/'+path, body=data, headers=headers)
        response = conn.getresponse()
        body = response.read()
        record(method=method, path=path, http=response.status, expected=expected,
               bytes=len(body), elapsed_ms=round(1000*(time.monotonic()-started), 2))
        if response.status != expected:
            raise UnexpectedStatus(method, path, response.status, expected)
        return body
    finally:
        conn.close()


def script(argv, cwd=WORK, env=ENV, reject=None):
    result = subprocess.run(argv, env=env, cwd=cwd, text=True, capture_output=True, timeout=180)
    output = result.stdout + result.stderr
    check(not any(x in output for x in (ADMIN, DEV, env.get('ART_PASSWORD') or ADMIN)), 'no credentials in script output')
    record(command=Path(argv[0]).name, exit_code=result.returncode,
           http=re.findall(r'HTTP(?:-код:)? (\d{3})', output))
    if reject:
        check(result.returncode != 0 and reject in output, 'expected rejection: '+reject)
    else:
        check(result.returncode == 0, 'command returned zero')
    return result.stdout


def ui(action, name='', source=''):
    env = dict(ENV, DEV_PASSWORD=DEV)
    if action == 'onboard':
        text = (ROOT/'task03-login/README.md').read_text()
        env['FIRST_LOGIN'] = re.search(r'^- Password: `([^`]+)`', text, re.M)[1]
    record(browser=action, resource=name)
    result = subprocess.run(['node','ci/ui.cjs',action,name,source], env=env, timeout=155)
    if result.returncode != 0 and (WORK/'ui-error.json').exists():
        record(ui_failure=json.loads((WORK/'ui-error.json').read_text()))
    check(result.returncode == 0, 'Playwright '+action)


def repo(name, kind='Local', source=''):
    ui(kind, name, source)
    verify_repo(name, kind)
    return name


def verify_repo(name, kind='Local'):
    listing = json.loads(request('api/repositories'))
    package = 'Generic' if kind == 'Local' else 'Maven'
    check(any(r['key'] == name and r['type'] == kind.upper() and
              r['packageType'] == package for r in listing), f'{name} {kind} {package}')


def path(v='1.0.0', name=MAIN):
    return f'{name}/myapp/{v}/myapp-{v}.tar.gz'


def archive(v='1.0.0'):
    return WORK/f'myapp-{v}.tar.gz'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def same(a, b):
    record(sha256=sha(a), reference=sha(b))
    check(a == b and sha(a) == sha(b), 'byte equality and SHA-256')


def build(v):
    source = WORK/v
    source.mkdir()
    (source/'VERSION').write_text(v+'\n')
    (source/'main.py').write_text(f"print('hello from myapp v{v}')\n")
    script(['tar','-czf',archive(v),'-C',source,'.'])
    with tarfile.open(archive(v)) as tar:
        check(tar.extractfile('./VERSION').read().decode().strip() == v, 'archive version '+v)
        check(tar.extractfile('./main.py').read() == (source/'main.py').read_bytes(), 'archive main.py')


def metadata(v='1.0.0'):
    return json.loads(request('api/storage/'+path(v)))


def task03():
    ui('onboard')
    # New password must work for an authenticated write, not just load the UI.
    obj = json.loads(request(f'example-repo-local/{TAG}/identity.txt','PUT',TAG.encode(),201))
    check(obj['createdBy']=='admin' and obj['repo']=='example-repo-local', 'authenticated admin PUT')


def task04():
    repo(MAIN)


def task05():
    verify_repo(MAIN)
    verify_repo('example-repo-local')


def task06():
    build('1.0.0')


def task07():
    out = script(['bash',ROOT/'task07-upload/upload.sh'], env=dict(ENV,ART_WRITE_OUT='\nHTTP %{http_code}\n'))
    body, code = out.rsplit('HTTP ',1)
    check(code.strip()=='201','upload.sh HTTP 201')
    obj = json.loads(body)
    check(obj['repo']==MAIN and obj['checksums']['sha256']==sha(archive().read_bytes()), 'upload.sh response digest')
    (WORK/'put.json').write_text(json.dumps(obj))


def task08():
    obj = metadata()
    put = json.loads((WORK/'put.json').read_text())
    for algorithm in ('sha256','sha1','md5'):
        check(obj['checksums'][algorithm] == put['checksums'][algorithm] ==
              hashlib.new(algorithm,archive().read_bytes()).hexdigest(), algorithm+' API = upload = local')


def task09():
    data = request(path())
    same(data,archive().read_bytes())
    (WORK/'download').write_bytes(data)
    script(['tar','-tzf','download'])


def task10():
    digest = metadata()['checksums']['sha256']
    original = (WORK/'download').read_bytes()
    damaged = WORK/'damaged'
    damaged.write_bytes(original+b'corruption')
    check(sha(original)==digest and sha(damaged.read_bytes())!=digest, 'original accepted, changed copy detected')


def task11():
    build('1.0.1')
    request(path('1.0.1'),'PUT',archive('1.0.1').read_bytes(),201)
    versions = [request(path(v)) for v in ('1.0.0','1.0.1')]
    check(versions[0]!=versions[1], 'two distinct published archives')
    for data,v in zip(versions,['1.0.0','1.0.1']):
        same(data,archive(v).read_bytes())


def task12():
    obj = metadata()
    check(obj['repo']==MAIN and obj['path']=='/'+path().split('/',1)[1]
          and int(obj['size'])==archive().stat().st_size and obj['createdBy']=='admin'
          and obj['downloadUri'].endswith(path()), 'file path, size, owner, download URI')
    check(children(MAIN)==['1.0.0','1.0.1'], 'folder children')


def task13():
    value = script(['bash',ROOT/'task13-pipe/info.sh']).strip()
    check(value == metadata()['checksums']['sha256'] == sha(archive().read_bytes()), 'info.sh = API = archive')


def task14():
    cmd = ['bash',ROOT/'task14-checksum/checked-upload.sh']
    check('HTTP-код: 201' in script(cmd), 'valid checksum accepted')
    script(cmd, env=dict(ENV,SUM='0000'), reject='HTTP-код: 409')
    accepted = path('1.0.1').replace('/1.0.1/','/1.0.1-checked/')
    same(request(accepted),archive('1.0.1').read_bytes())
    script(cmd, env=dict(ENV,SUM='0000',ART_REPO='example-repo-local'), reject='HTTP-код: 409')
    request('api/storage/'+accepted.replace(MAIN+'/','example-repo-local/'),expected=404)


def task15():
    for field,pattern,count in [('name','myapp*',3),('path','myapp/1.0.0*',1)]:
        query = 'items.find('+json.dumps({'repo':MAIN,field:{'$match':pattern}})+')'
        rows = json.loads(request('api/search/aql','POST',query.encode(),content='text/plain'))['results']
        check(len(rows)==count and any(r['repo']+'/'+r['path']+'/'+r['name']==path() for r in rows),
              f'AQL {pattern} returns {count} including exact 1.0.0')


def children(name):
    obj = json.loads(request('api/storage/'+name+'/myapp/'))
    return sorted(c['uri'][1:] for c in obj['children'] if c['folder'])


def publish(name, version):
    cwd = WORK/'pro02-publish'
    output = script(['./publish.sh',version],cwd,dict(ENV,ART_REPO=name))
    check('PUT HTTP 201' in output and 'SHA-256 совпадает' in output, 'publish.sh 201 and digest')
    local = (cwd/f'myapp-{version}.tar.gz').read_bytes()
    same(request(path(version,name)),local)
    return local


def pro01():
    name = repo('retention-'+TAG)
    versions = ['1.0.'+str(i) for i in range(5)]
    for v in versions:
        publish(name,v)
    args = ['bash',ROOT/'pro01-cleanup/cleanup.sh']
    env = dict(ENV,ART_REPO=name)
    preview = script(args,env=env)
    check(re.findall('К удалению: (.*)',preview)==versions[:3] and children(name)==versions, 'dry run leaves five versions')
    check(name=='retention-'+TAG, 'only disposable retention repository')
    deleted = script(args+['--apply'],env=env)
    check(re.findall('Удалено: (.*)',deleted)==versions[:3] and children(name)==versions[3:], 'keep 1.0.3 and 1.0.4')
    repeated = script(args+['--apply'],env=env)
    check('Удалено:' not in repeated and children(name)==versions[3:], 'idempotent retention')


def pro02():
    publish(MAIN,'1.0.2')
    cwd = WORK/'pro02-publish'
    cmd = ['./publish.sh','1.0.3']
    script(cmd,cwd,{k:v for k,v in ENV.items() if k!='ART_PASSWORD'},'ART_PASSWORD')
    script(['./publish.sh','bad-version'],cwd,ENV,'Некорректная версия')
    script(cmd,cwd,dict(ENV,ART_PASSWORD=secrets.token_hex(20)),'HTTP 401')
    time.sleep(4)
    request('api/storage/'+path('1.0.3'),expected=404)


def deployed(v):
    folder = WORK/'pro03-deploy/deploy'
    check((folder/'VERSION').read_text().strip()==v, 'deployed '+v)
    same((folder/'main.py').read_bytes(), (WORK/'pro02-publish/myapp/main.py').read_bytes())


def pro03():
    for v in ['1.1.0','1.1.1']:
        publish(MAIN,v)
        script(['./deploy.sh'],WORK/'pro03-deploy')
        deployed(v)


def pro04():
    ui('permissions', MAIN)
    target = MAIN+'/developer-test/test.txt'
    data = b'test\n'
    # Permission changes propagate from Access to Artifactory asynchronously.
    # Retry only a denied first write, never repeat a successful upload.
    deadline = time.monotonic() + 45
    while True:
        try:
            uploaded = json.loads(request(target,'PUT',data,201,'developer'))
            break
        except UnexpectedStatus as error:
            if error.status != 403 or time.monotonic() >= deadline:
                raise
            record(waiting_for='developer deploy permission')
            time.sleep(5)
    check(uploaded['createdBy']=='developer', 'uploaded by developer')
    request(target,'DELETE',expected=403,user='developer')
    same(request(target,user='developer'),data)
    request(target,'DELETE',expected=204)
    request('api/storage/'+target,expected=404)


def pro05():
    script(['./publish.sh','1.2.0'],WORK/'pro02-publish',
           {k:v for k,v in ENV.items() if k!='ART_PASSWORD'},'ART_PASSWORD')
    publish(MAIN,'1.2.0')
    with tempfile.TemporaryDirectory(dir=WORK) as home:
        auth = Path(home)/'.netrc'
        auth.write_text(f'machine 127.0.0.1 login admin password {ADMIN}\n')
        auth.chmod(0o600)
        check(stat.S_IMODE(auth.stat().st_mode)==0o600,'netrc mode 600')
        data = script(['curl','-fsSn',BASE+'/api/repositories'],env={'HOME':home,'PATH':os.environ['PATH']})
        check(any(r['key']==MAIN for r in json.loads(data)), 'curl -n with isolated HOME')
    check(not auth.exists(),'temporary netrc removed')


def pro06():
    repo(REMOTE,'Remote')
    first,second = [request(REMOTE+'/'+JAR) for _ in range(2)]
    same(first,second)
    cache = json.loads(request('api/storage/'+REMOTE+'-cache/'+JAR))
    check(cache['checksums']['sha256']==sha(first)==JAR_SHA and int(cache['size'])==len(first), 'cache API = pinned JUnit SHA-256')
    (WORK/'junit.jar').write_bytes(first)
    with zipfile.ZipFile(WORK/'junit.jar') as jar:
        check('org/junit/Test.class' in jar.namelist() and jar.testzip() is None, 'JAR classes and CRC')


def pro07():
    name = repo('all-'+TAG,'Virtual',REMOTE)
    data = request(name+'/'+JAR)
    same(data,(WORK/'junit.jar').read_bytes())
    check(sha(data)==JAR_SHA,'trusted JUnit digest via virtual')


def pro08():
    dev,prod = [repo(stage+'-'+TAG) for stage in ('dev','prod')]
    v='1.2.0'
    publish(dev,v)
    data=request(path(v,dev))
    request(path(v,prod),'PUT',data,201)
    same(data,request(path(v,prod)))
    for name in (dev,prod):
        obj=json.loads(request('api/storage/'+path(v,name)))
        check(obj['checksums']['sha256']==sha(data), name+' storage digest')


def pro09():
    cwd=WORK/'pro09-pipeline'
    app=WORK/'pro02-publish/myapp'
    (app/'VERSION').write_text('1.3.0\n')
    output=script(['./pipeline.sh','1.3.0'],cwd)
    check('PUT HTTP 201' in output and 'OK: в продуктиве версия 1.3.0' in output,'pipeline confirmation')
    same(request(path('1.3.0')),(app.parent/'myapp-1.3.0.tar.gz').read_bytes())
    deployed('1.3.0')
    script(['./pipeline.sh','9.9.9'],cwd,ENV,'Нет исходников версии 9.9.9')
    request('api/storage/'+path('9.9.9'),expected=404)
    deployed('1.3.0')


def pro10():
    # Execute the actual workflow bodies. The only credentials are for this VM.
    name = repo('myapp-local')
    runner = WORK/'publish-workflow'
    runner.mkdir()
    version = os.environ['GITHUB_RUN_NUMBER']
    env = dict(PATH=os.environ['PATH'],GITHUB_RUN_NUMBER=version)
    steps=json.loads(subprocess.check_output(['ruby','-ryaml','-rjson','-e',
        'puts YAML.load_file(ARGV[0])["jobs"]["build-and-publish"]["steps"].to_json',
        '.github/workflows/publish.yml']))
    for step in steps[1:4]:
        script(['bash','-euo','pipefail','-c',step['run']],runner,env)
    matches = [step for step in steps if step.get('name') == 'Опубликовать в Artifactory']
    check(len(matches)==1 and 'run' in matches[0], 'one publication command in publish.yml')
    publish_step = matches[0]
    result=script(['bash','-euo','pipefail','-c',publish_step['run']],runner,
                  dict(env,ART_URL=BASE,ART_USER='admin',ART_PASSWORD=ADMIN))
    check('Опубликовано, HTTP 201' in result,'publish.yml actual PUT 201')
    same(request(path(version,name)),(runner/f'myapp-{version}.tar.gz').read_bytes())
    record(publication='PASS',target='ephemeral Artifactory')


if __name__=='__main__':
    try:
        if ID.startswith('pro'):
            for directory in ['pro02-publish','pro03-deploy','pro09-pipeline']:
                if not (WORK/directory).exists():
                    shutil.copytree(ROOT/directory,WORK/directory)
        if not re.fullmatch(r'(task|pro)\d\d',ID):
            raise ValueError('unknown step')
        globals()[ID]()
    except Exception as exc:
        record(error=type(exc).__name__)
        raise
    finally:
        (WORK/'results'/f'{ID}.json').write_text(json.dumps(EVENTS,indent=2))
