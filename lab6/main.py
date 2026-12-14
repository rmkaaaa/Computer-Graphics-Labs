import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from math import isfinite
from pathlib import Path
from threading import Timer

from math3d import around, determinant, identity, multiply, rodrigues, scaling, translation
from mesh import gear, letter
from render import render

ROOT = Path(__file__).resolve().parent


def vector(values, size=3, limit=1e5):
    if len(values)!=size:
        raise ValueError("Неверное число координат")
    numbers = list(map(float,values))
    if any(not isfinite(x) or abs(x)>limit for x in numbers):
        raise ValueError("Введи конечные числа допустимого размера")
    return numbers


def compute(data):
    matrix = [vector(row,4,1e7) for row in data['matrix']]
    if len(matrix)!=4 or matrix[3]!=[0,0,0,1]:
        raise ValueError("Некорректная матрица моделирования")
    p1,p2,light = [vector(data[key]) for key in ('p1','p2','light')]
    operation = data.get('op')
    if operation=='reset':
        matrix = identity()
    elif operation:
        if operation=='translation':
            new = translation(vector(data['shift']))
        elif operation=='scaling':
            new = scaling(vector(data['scale']))
        elif operation in ('x','y','z','axis'):
            angle = vector([data['angle']],1)[0]
            if operation=='axis':
                new = around(p1,p2,angle)
            else:
                direction = tuple(int(i=='xyz'.index(operation)) for i in range(3))
                new = rodrigues(direction,angle)
        else:
            raise ValueError("Неизвестное преобразование")
        matrix = multiply(new,matrix)
        if abs(determinant(matrix))<1e-10 or any(abs(x)>1e7 for row in matrix for x in row):
            raise ValueError("Слишком большой или малый итоговый масштаб")
    seed = int(data['seed'])
    if abs(seed)>2**53-1:
        raise ValueError("Seed вне допустимого диапазона")
    layers = int(data['layers'])
    if not 1<=layers<=16:
        raise ValueError("Число слоёв от 1 до 16")
    model = letter() if data['model']=='letter' else gear(seed,layers)
    yaw,pitch,zoom,fov = vector(data['camera'],4)
    if not (-89<=pitch<=89 and .2<=zoom<=4 and 20<=fov<=90):
        raise ValueError("Недопустимые параметры камеры")
    w,h = map(int,data['size'])
    if not (32<=w<=960 and 32<=h<=640):
        raise ValueError("Недопустимый размер кадра")
    result = render(model,matrix,yaw,pitch,zoom,fov,p1,p2,light,w,h,
                    wire=data['wire'],cull=data['cull'])
    result['matrix'] = matrix
    return result


class Handler(BaseHTTPRequestHandler):
    def reply(self,status,content_type,body):
        self.send_response(status)
        self.send_header('Content-Type',content_type)
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path=='/':
            self.reply(200,'text/html; charset=utf-8',(ROOT/'index.html').read_bytes())
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path!='/render':
            self.send_error(404)
            return
        try:
            size = int(self.headers.get('Content-Length','0'))
            if not 0<size<=16000:
                raise ValueError("Неверный размер запроса")
            result = compute(json.loads(self.rfile.read(size)))
            status,kind,body = 200,'application/json',json.dumps(result,allow_nan=False).encode()
        except (ValueError,TypeError,KeyError,IndexError,OverflowError) as err:
            status,kind,body = 400,'text/plain; charset=utf-8',str(err).encode()
        try:
            self.reply(status,kind,body)
        except (BrokenPipeError,ConnectionResetError):
            pass

    def log_message(self,*args):
        pass


if __name__=='__main__':
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
        url = f'http://127.0.0.1:{server.server_port}'
        print(f'Открой в браузере {url}',flush=True)
        opener = Timer(.4,webbrowser.open,args=(url,))
        opener.daemon = True
        opener.start()
        server.serve_forever()
