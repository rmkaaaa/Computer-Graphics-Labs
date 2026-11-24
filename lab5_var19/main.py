import json
import math
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock, Timer
from time import perf_counter
from geometry import cohen, liang, hodgman, weiler

ROOT = Path(__file__).resolve().parent
scene = None
lock = Lock()


def numbers(values, count):
    if len(values)!=count:
        raise ValueError("Проверь количество координат")
    result = tuple(map(float,values))
    if not all(math.isfinite(x) and abs(x)<=1e7 for x in result):
        raise ValueError("Нужны конечные координаты в пределах ±10 миллионов")
    return result


def compute(data):
    global scene
    box = numbers(data['box'],4)
    if box[2]-box[0]<=1e-7 or box[3]-box[1]<=1e-7:
        raise ValueError("У окна должны быть положительные размеры")
    mode = data['mode']
    if mode=='big':
        from spatial import Scene
        with lock:
            if scene is None:
                scene = Scene()
        start = perf_counter()
        result = scene.visible(box)
        return dict(lines=result.round(5).tolist(),ms=(perf_counter()-start)*1000)
    if mode=='lines':
        lines = [numbers(s,4) for s in data['lines']]
        ops = [[0,0],[0,0]]
        results = [[p for s in lines if (p:=fn(s,box,c)) is not None]
                   for fn,c in zip((cohen,liang),ops)]
        return dict(lines=results[int(data['method'])],ops=ops)
    rings = [[numbers(p,2) for p in ring] for ring in data['rings']]
    if int(data['method'])==0:
        return dict(rings=[hodgman(rings[0],box)])
    return dict(rings=weiler(rings,box))


class Handler(BaseHTTPRequestHandler):
    def reply(self,code,kind,content):
        self.send_response(code)
        self.send_header('Content-Type',kind)
        self.send_header('Content-Length',str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        if self.path=='/':
            self.reply(200,'text/html; charset=utf-8',(ROOT/'index.html').read_bytes())
        elif self.path=='/example.txt':
            self.reply(200,'text/plain',(ROOT/'example.txt').read_bytes())
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path!='/clip' or self.headers.get('Content-Type')!='application/json':
            self.send_error(400)
            return
        try:
            size = int(self.headers['Content-Length'])
            if not 0<size<=2000000:
                raise ValueError("Слишком большой запрос")
            result = compute(json.loads(self.rfile.read(size)))
            self.reply(200,'application/json',json.dumps(result).encode())
        except (ValueError,KeyError,IndexError,TypeError,ArithmeticError) as e:
            self.reply(400,'text/plain; charset=utf-8',str(e).encode())

    def log_message(self,*args):
        pass


if __name__=='__main__':
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
        url = 'http://127.0.0.1:'+str(server.server_port)
        print('Открой в браузере',url,flush=True)
        Timer(.4,webbrowser.open,args=(url,)).start()
        server.serve_forever()
