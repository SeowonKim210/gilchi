# 미리캔버스로 파일을 넘기기 위한 임시 로컬 서버 (TD textport)
B = op('/project1')
ws = B.op('tmp_serve') or B.create(webserverDAT, 'tmp_serve')
cb = B.op('tmp_serve_cb') or B.create(textDAT, 'tmp_serve_cb')
cb.text = r'''
import os
ROOT = r'C:/Users/sw321/Desktop/RED_SHOES_TD/제출/'
def _cors(response):
    response['Access-Control-Allow-Origin'] = '*'
    response['Access-Control-Allow-Methods'] = 'GET, OPTIONS'
    response['Access-Control-Allow-Headers'] = '*'
    response['Access-Control-Allow-Private-Network'] = 'true'
def onHTTPRequest(webServerDAT, request, response):
    _cors(response)
    if request.get('method') == 'OPTIONS':
        response['statusCode'] = 204
        response['statusReason'] = 'No Content'
        return response
    name = request.get('uri', '/').split('?')[0].lstrip('/')
    from urllib.parse import unquote
    path = ROOT + unquote(name)
    if name and os.path.isfile(path):
        response['statusCode'] = 200
        response['statusReason'] = 'OK'
        response['Content-Type'] = 'application/octet-stream'
        response['data'] = open(path, 'rb').read()
    else:
        response['statusCode'] = 404
        response['statusReason'] = 'Not Found'
        response['data'] = 'not found'
    return response
def onWebSocketOpen(webServerDAT, client, uri): return
def onWebSocketClose(webServerDAT, client): return
def onWebSocketReceiveText(webServerDAT, client, data): return
def onWebSocketReceiveBinary(webServerDAT, client, data): return
def onServerStart(webServerDAT): return
def onServerStop(webServerDAT): return
'''
ws.par.callbacks = cb
ws.par.port = 9988
ws.par.active = True
print('serving on 9988', ws.errors())
