"""Local-only llama.cpp lifecycle. Each run owns its listener. No model downloads or API clients."""

import atexit, hashlib, http.client, json, os, secrets, socket, subprocess, threading, time
from pathlib import Path

MODEL = 'Qwen3.5-9B-Q6_K.gguf'
SHA = '91898433cf5ce0a8f45516a4cc3e9343b6e01d052d01f684309098c66a326c59'
ROOT = Path(__file__).resolve().parents[1]
HOST = '127.0.0.1'
PIN = ROOT / 'scripts' / 'runtime14.json'


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def verify(home):
    home = Path(home).resolve()
    spec = json.loads(PIN.read_bytes())
    files = {p.name for p in home.iterdir() if p.suffix.lower() == '.dll'}
    if files != {x for x in spec if x.lower().endswith('.dll')}:
        raise RuntimeError('本机推理库与清单不符')
    for k, h in spec.items():
        if Path(k).name != k or digest(home / k) != h:
            raise RuntimeError('运行库校验失败 ' + k)
    model = home.parent / 'models' / MODEL
    if digest(model) != SHA:
        raise RuntimeError('权重摘要不符')
    return home / 'llama-server.exe', model


def settings():
    return [
        '--offline',
        '--host',
        HOST,
        '--no-webui',
        '--no-slots',
        '--no-mmproj',
        '--reasoning',
        'on',
        '--reasoning-budget',
        '768',
        '--reasoning-format',
        'deepseek',
        '--jinja',
        '--alias',
        'qc14',
        '-c',
        '32768',
        '-np',
        '8',
        '-ngl',
        '99',
        '--flash-attn',
        'on',
        '--cache-ram',
        '0',
        '-b',
        '2048',
        '-ub',
        '512',
        '--no-warmup',
        '--seed',
        '42',
    ]


class Server:
    def __init__(self, home):
        self.home = Path(home).resolve()
        self.secret = secrets.token_hex(24)
        self.process = None
        self.lock = threading.Lock()
        self.port = None
        atexit.register(self.close)

    def close(self):
        with self.lock:
            p, self.process = self.process, None
            if p is not None and p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()

    def start(self, log=None):
        with self.lock:
            if self.process and self.process.poll() is None:
                return
            exe, model = verify(self.home)
            with socket.socket() as s:
                s.bind((HOST, 0))
                self.port = s.getsockname()[1]
            args = [str(exe), '-m', str(model), '--port', str(self.port), *settings()]
            env = {
                k: v
                for k, v in os.environ.items()
                if not k.startswith(('LLAMA_', 'HF_', 'OPENAI_', 'QC_'))
            }
            env.update(LLAMA_API_KEY=self.secret, HF_HUB_OFFLINE='1')
            self.process = subprocess.Popen(
                args,
                cwd=self.home,
                env=env,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
                stdin=subprocess.DEVNULL,
                stdout=log or subprocess.DEVNULL,
                stderr=subprocess.STDOUT,
            )
            for _ in range(240):
                if self.process.poll() is not None:
                    raise RuntimeError('本地引擎提前结束')
                try:
                    if self.request('/health', None, 3).get('status') == 'ok':
                        return
                except (OSError, ValueError, http.client.HTTPException):
                    pass
                time.sleep(0.5)
            raise TimeoutError('模型启动超时')

    def request(self, path, body, timeout=300):
        if not self.process or self.process.poll() is not None:
            raise RuntimeError('本机引擎未运行')
        c = http.client.HTTPConnection(HOST, self.port, timeout=timeout)
        headers = {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + self.secret}
        try:
            c.request(
                'GET' if body is None else 'POST',
                path,
                body=None if body is None else json.dumps(body, ensure_ascii=False).encode(),
                headers=headers,
            )
            resp = c.getresponse()
            data = json.loads(resp.read(2000000))
            if resp.status != 200:
                raise ValueError('推理状态 ' + str(resp.status))
            return data
        finally:
            c.close()

    def structured(self, system, content, limit, schema):
        return self.infer(system, content, limit, True, schema)

    def infer(self, system, content, limit=360, thinking=True, schema=None):
        body = dict(
            model='qc14',
            messages=[dict(role='system', content=system), dict(role='user', content=content)],
            max_tokens=limit,
            temperature=0,
            seed=42,
            cache_prompt=True,
            chat_template_kwargs=dict(enable_thinking=thinking),
        )
        if schema is not None:
            body['response_format'] = dict(type='json_object', schema=schema)
        response = self.request('/v1/chat/completions', body)
        row = response['choices'][0]
        if row.get('finish_reason') != 'stop':
            raise ValueError('输出未完成')
        return row['message']['content'].strip(), response['usage']


def configured():
    home = os.environ.get('QC14_RUNTIME')
    return Server(home) if home else None
