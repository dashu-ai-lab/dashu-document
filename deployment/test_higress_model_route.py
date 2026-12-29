#!/usr/bin/env python3
"""隔离 Higress 路由联调：只向私有合成供应商发请求，不访问正式市场或模型。"""
import base64
import json
import os
from pathlib import Path
import secrets
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

from full_stack import docker_command

IMAGE = "higress-registry.cn-hangzhou.cr.aliyuncs.com/higress/all-in-one@sha256:50713e6b4f0e048c8eaeae6e08f13d7bcc586f5306c05c6abc6ea91993e813a8"
PROVIDER = r'''
import json, re, sys, time
from http.server import BaseHTTPRequestHandler, HTTPServer
trace = sys.argv[1]
messages = [{'role': 'system', 'content': 'fixture system'},
            {'role': 'user', 'content': 'fixture previous question'},
            {'role': 'assistant', 'content': 'fixture previous answer'},
            {'role': 'user', 'content': 'protocol-' + trace}]
tools = [{'type': 'function', 'function': {'name': 'read_fixture',
    'description': 'Read a synthetic value', 'parameters': {'type': 'object',
    'properties': {'name': {'type': 'string'}}, 'required': ['name']}}}]
call = {'id': 'tool-' + trace, 'type': 'function', 'function': {
    'name': 'read_fixture', 'arguments': '{"name":"probe"}'}}
class Handler(BaseHTTPRequestHandler):
    # 独立上游直接断言完整协议，不依赖客户端的响应断言。
    def protocol(self, body):
        first = dict(model='fixture', messages=messages, tools=tools, max_tokens=38, stream=False)
        second = dict(model='fixture', messages=messages + [
            {'role': 'assistant', 'content': None, 'tool_calls': [call]},
            {'role': 'tool', 'tool_call_id': call['id'], 'content': 'fixture value'}],
            tools=tools, max_tokens=38, stream=True, stream_options={'include_usage': True})
        print('protocol received ' + str(body.get('stream')), flush=True)
        if body == first:
            payload = json.dumps({'id': 'receipt-' + trace, 'choices': [
                {'message': {'role': 'assistant', 'content': None, 'tool_calls': [call]},
                 'finish_reason': 'tool_calls'}]}).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            print('protocol accepted nonstream ' + trace, flush=True)
            return
        assert body == second
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.send_header('Cache-Control', 'no-cache')
        self.end_headers()
        for event in ({'choices': [{'delta': {'content': 'fixture '}}]},
                      {'choices': [{'delta': {'content': 'value'}}]},
                      {'choices': [{'delta': {}, 'finish_reason': 'stop'}],
                       'usage': {'prompt_tokens': 12, 'completion_tokens': 5, 'total_tokens': 17}}):
            self.wfile.write(('data: ' + json.dumps(event) + '\n\n').encode())
            self.wfile.flush()
            time.sleep(0.05)
        self.wfile.write(b'data: [DONE]\n\n')
        self.wfile.flush()
        print('protocol accepted stream ' + trace, flush=True)
    def log_message(self, *_):
        pass
    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            assert self.path == '/v1/chat/completions'
            assert self.headers.get('Authorization') == 'Bearer fixture-provider-token'
            if body.get('messages', [{}])[0].get('role') == 'system':
                self.protocol(body)
                return
            message = body['messages'][0]['content']
            assert re.fullmatch(r'fixture-(probe|[0-9a-f]{32})', message)
            assert body['model'] == 'fixture' and body['max_tokens'] == 38 and body['stream'] is False
        except Exception:
            self.send_error(400)
            return
        print('fixture accepted ' + message, flush=True)
        data = json.dumps({'id': 'receipt-' + message, 'choices': [{'message': {'content': '隔离供应商成果'}}],
                           'usage': {'prompt_tokens': 12, 'completion_tokens': 5, 'total_tokens': 17}}).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)
HTTPServer(('0.0.0.0', 18080), Handler).serve_forever()
'''


def run(*args, capture=False, **kwargs):
    return subprocess.run(args, check=True, text=True, capture_output=capture, **kwargs).stdout


def config(root, provider_ip):
    cert, key = root / 'cert.pem', root / 'key.pem'
    run('openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
        '-subj', '/CN=localhost', '-addext', 'subjectAltName=DNS:localhost,IP:127.0.0.1',
        '-keyout', str(key), '-out', str(cert), capture=True)
    for d in ('mcpbridges', 'ingresses', 'secrets'):
        (root / 'data' / d).mkdir(parents=True)
    def obj(kind, name, api, **fields):
        return {'apiVersion': api, 'kind': kind, 'metadata': {'name': name, 'namespace': 'higress-system',
            'creationTimestamp': '2000-01-01T00:00:00Z', 'resourceVersion': '1'}, **fields}
    bridge = obj('McpBridge', 'default', 'networking.higress.io/v1', spec={'registries': [
        {'name': 'fixture-provider', 'type': 'static', 'domain': f'{provider_ip}:18080', 'port': 80}]})
    ingress = obj('Ingress', 'fixture-model', 'networking.k8s.io/v1', spec={
        'tls': [{'hosts': ['*'], 'secretName': 'fixture-cert'}], 'rules': [{'http': {
            'paths': [{'path': '/v1/chat/completions', 'pathType': 'Exact', 'backend': {'resource': {
                'apiGroup': 'networking.higress.io', 'kind': 'McpBridge', 'name': 'default'}}}]}}]})
    ingress['metadata']['annotations'] = {'higress.io/destination': 'fixture-provider.static'}
    secret = obj('Secret', 'fixture-cert', 'v1', type='kubernetes.io/tls', data={
        'tls.crt': base64.b64encode(cert.read_bytes()).decode(), 'tls.key': base64.b64encode(key.read_bytes()).decode()})
    for file, value in [('mcpbridges/default.yaml', bridge), ('ingresses/fixture-model.yaml', ingress),
                        ('secrets/fixture-cert.yaml', secret)]:
        (root / 'data' / file).write_text(json.dumps(value))
    return cert


def wait_route(url, cert):
    ctx = ssl.create_default_context(cafile=str(cert))
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    payload = json.dumps({'model': 'fixture', 'messages': [{'role': 'user', 'content': 'fixture-probe'}],
                          'max_tokens': 38, 'stream': False}).encode()
    request = urllib.request.Request(url + '/v1/chat/completions', payload, {
        'Content-Type': 'application/json', 'Authorization': 'Bearer fixture-provider-token'})
    # 回环探针不继承代理；仅对合成健康探针重试，不重发实际任务。
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=ctx))
    deadline = time.monotonic() + 75
    last = None
    while time.monotonic() < deadline:
        try:
            with opener.open(request, timeout=3) as response:
                data = json.load(response)
                if data['id'] == 'receipt-fixture-probe' and data['usage']['total_tokens'] == 17:
                    return
                raise RuntimeError('unexpected provider receipt')
        except (OSError, urllib.error.URLError) as e:
            last = e
        time.sleep(1)
    raise RuntimeError(f'Higress fixture route did not become ready: {last}')


def check_protocol(url, cert, trace):
    """同一路由只发送两轮请求；不对业务请求做自动重试。"""
    ctx = ssl.create_default_context(cafile=str(cert))
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),
                                         urllib.request.HTTPSHandler(context=ctx))
    messages = [{'role': 'system', 'content': 'fixture system'},
                {'role': 'user', 'content': 'fixture previous question'},
                {'role': 'assistant', 'content': 'fixture previous answer'},
                {'role': 'user', 'content': 'protocol-' + trace}]
    tools = [{'type': 'function', 'function': {'name': 'read_fixture',
        'description': 'Read a synthetic value', 'parameters': {'type': 'object',
        'properties': {'name': {'type': 'string'}}, 'required': ['name']}}}]
    payload = {'model': 'fixture', 'messages': messages, 'tools': tools,
               'max_tokens': 38, 'stream': False}

    def request():
        return opener.open(urllib.request.Request(url + '/v1/chat/completions',
            json.dumps(payload).encode(), {'Content-Type': 'application/json',
            'Authorization': 'Bearer fixture-provider-token'}), timeout=15)

    with request() as response:
        data = json.load(response)
        choice = data['choices'][0]
        message = choice['message']
        call = message['tool_calls'][0]
        assert response.status == 200 and data['id'] == 'receipt-' + trace
        assert choice['finish_reason'] == 'tool_calls' and len(message['tool_calls']) == 1
        assert call['id'] == 'tool-' + trace and call['function']['name'] == 'read_fixture'
        assert json.loads(call['function']['arguments']) == {'name': 'probe'}
    # 工具结果只能由调用端回填；网关不执行工具。
    messages.extend([message, {'role': 'tool', 'tool_call_id': call['id'], 'content': 'fixture value'}])
    payload.update(stream=True, stream_options={'include_usage': True})
    chunks, terminal, usage, done = [], None, None, False
    with request() as response:
        assert response.status == 200 and response.headers.get_content_type() == 'text/event-stream'
        for raw in response:
            line = raw.decode().strip()
            if not line.startswith('data: '):
                continue
            if line[6:] == '[DONE]':
                done = True
                break
            event = json.loads(line[6:])
            for choice in event['choices']:
                if 'content' in choice['delta']:
                    chunks.append(choice['delta']['content'])
                terminal = choice.get('finish_reason', terminal)
            usage = event.get('usage', usage)
    assert chunks == ['fixture ', 'value'] and terminal == 'stop' and done
    assert usage == {'prompt_tokens': 12, 'completion_tokens': 5, 'total_tokens': 17}
    print(f'PROTOCOL_READY=1 trace={trace} nonstream=200 stream=200 increments={len(chunks)} done=1', flush=True)


def main():
    # 固定本机 Docker context，忽略环境里的远端地址或隐式 context 覆盖。
    docker_env = {k: v for k, v in os.environ.items() if k not in ('DOCKER_HOST', 'DOCKER_CONTEXT')}
    docker_base = docker_command(docker_env)

    def docker(*args, capture=False):
        return run(*docker_base, *args, capture=capture, env=docker_env)

    protocol = sys.argv[1:] == ['--protocol']
    suffix = secrets.token_hex(5)
    network, gw, provider = (f'dashu-route-{suffix}-{name}' for name in ('net', 'gw', 'provider'))
    owned = []
    network_id = None
    with tempfile.TemporaryDirectory(prefix='dashu-higress-route-') as tmp:
        root = Path(tmp)
        try:
            network_id = docker('network', 'create', network, capture=True).strip()
            provider_id = docker('create', '--pull', 'never', '--name', provider, '--network', network,
                                 '--entrypoint', '/usr/bin/python3', IMAGE, '-u', '-c', PROVIDER, suffix,
                                 capture=True).strip()
            owned.append(provider_id)
            docker('start', provider)
            ip = docker('inspect', '-f', '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}', provider,
                        capture=True).strip()
            cert = config(root, ip)
            gw_id = docker('create', '--pull', 'never', '--name', gw, '--network', network,
                           '-p', '127.0.0.1::8443', '-e', 'MODE=gateway', '-e', 'GATEWAY_AUTO_HTTPS_ENABLED=false',
                           '-e', 'GATEWAY_CONCURRENCY=2', IMAGE, capture=True).strip()
            owned.append(gw_id)
            docker('cp', str(root / 'data') + '/.', gw + ':/data')
            docker('start', gw)
            port = docker('port', gw, '8443/tcp', capture=True).strip().rsplit(':', 1)[1]
            url = 'https://localhost:' + port
            wait_route(url, cert)
            print('Higress TLS 1.3 fixture route ready', flush=True)
            if protocol:
                check_protocol(url, cert, suffix)
            elif len(sys.argv) > 1:
                env = dict(os.environ, DASHU_TEST_HIGRESS_URL=url, DASHU_TEST_HIGRESS_CERT=str(cert))
                run(*sys.argv[1:], env=env)
            lines = docker('logs', provider, capture=True).splitlines()
            accepted = [line for line in lines if line.startswith('fixture accepted ')]
            tasks = [line for line in accepted if not line.endswith('fixture-probe')]
            if protocol:
                expected = ['protocol received False', 'protocol accepted nonstream ' + suffix,
                            'protocol received True', 'protocol accepted stream ' + suffix]
                actual = [line for line in lines if line.startswith('protocol ')]
                if actual != expected or tasks:
                    raise RuntimeError(f'unexpected physical protocol requests: {actual}')
                print('provider protocol requests: exactly 1 nonstream + 1 stream', flush=True)
            elif len(sys.argv) > 1 and len(tasks) != 1:
                raise RuntimeError(f'expected exactly one synthetic task request, got {len(tasks)}')
            print(f'provider task requests: {len(tasks)}', flush=True)
            for task in tasks:
                print(task, flush=True)
        except Exception:
            if len(owned) == 2:
                for log in ('controller', 'gateway', 'apiserver'):
                    subprocess.run([*docker_base, 'exec', owned[-1], 'tail', '-n', '8',
                                    f'/var/log/higress/{log}.log'], check=False, env=docker_env)
            raise
        finally:
            # 仅清理本次 create 实际返回的对象 ID，不按名字或标签批量删除。
            for container_id in reversed(owned):
                docker('rm', '-f', container_id, capture=True)
            if network_id:
                docker('network', 'rm', network_id, capture=True)


if __name__ == '__main__':
    main()
