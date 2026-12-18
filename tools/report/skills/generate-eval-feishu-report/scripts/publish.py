"""Create one new private Feishu document. Never edit the source document or share it."""
import json
from pathlib import Path
import subprocess
import time

from draft import url
from render import highlights, number_string


class Publisher:
    def __init__(self, cli='lark-cli'):
        self.cli = cli

    def call(self, args, payload=None):
        cmd = [self.cli, *args, '--as', 'user']
        if payload is not None:
            cmd += ['--data', '-']
        result = subprocess.run(cmd, input=json.dumps(payload, ensure_ascii=False) if payload is not None else '',
                                capture_output=True, text=True, encoding='utf8', timeout=90)
        if result.returncode:
            raise ValueError('飞书请求失败，请核对登录、权限和创建回执')
        body = json.loads(result.stdout)
        if not body.get('ok', True) or body.get('code', 0):
            raise ValueError('飞书未接受请求，请核对创建回执')
        return body.get('data', body)

    def api(self, method, path, data=None, params=None):
        args = ['api', method, '/open-apis/' + path]
        if params:
            args.extend(['--params', json.dumps(params)])
        return self.call(args, data)

    def root(self, doc):
        blocks, params = [], {'page_size': 200}
        while True:
            page = self.api('GET', f'docx/v1/documents/{doc}/blocks/{doc}/children', params=params)
            blocks.extend(page.get('items', []))
            if not page.get('has_more'):
                return blocks
            params['page_token'] = page['page_token']

    def embed(self, token, b):
        """The API limits initial dimensions to 9. Extend the new sheet before writing."""
        book, sheet = token.rsplit('_', 1)
        base = f'sheets/v2/spreadsheets/{book}/'
        prefix = sheet + '!'
        matrix = grid(b)
        height, width = len(matrix), len(matrix[0])
        for axis, count in [('ROWS', height), ('COLUMNS', width)]:
            if count > 9:
                self.api('POST', base+'dimension_range', {'dimension': {
                    'sheetId': sheet,'majorDimension': axis, 'length': count-9}})
        self.api('POST', base+'sheets_batch_update', {'requests': [{'updateSheet': {'properties': {
            'sheetId': sheet, 'frozenRowCount': 1, 'frozenColCount': 1}}}]})
        for axis, start, end, size in [('COLUMNS', 1, 1, 330), ('COLUMNS', 2, width, 130),
                                        ('ROWS', 1, height, 53)]:
            if start > end:
                continue
            self.api('PUT', base+'dimension_range', {
                'dimension': {'sheetId':sheet, 'majorDimension':axis, 'startIndex':start, 'endIndex':end},
                'dimensionProperties': {'fixedSize':size}})
        last = chr(64+width)
        for start in range(0, height, 100):
            chunk = matrix[start:start+100]
            span = prefix + f'A{start+1}:{last}{start+len(chunk)}'
            self.api('PUT', base+'values', {'valueRange': {'range':span, 'values':chunk}})
            live = self.api('GET', base+'values/'+span.replace('!', '%21'),
                            params={'valueRenderOption':'UnformattedValue'})['valueRange']['values']
            if [[str(c) for c in row] for row in live] != [[str(c) for c in row] for row in chunk]:
                raise ValueError('飞书表格回读与预览不一致')
        formats = []
        def style(ranges, **attributes):
            for i in range(0, len(ranges), 40):
                formats.append({'ranges':[prefix+x for x in ranges[i:i+40]], 'style':attributes})
        style(['A1:'+last+'1'], foreColor='#FFFFFF', backColor='#244567', font={'bold':True},
              hAlign=1, vAlign=1, wrapStrategy=2)
        style([f'A2:{last}{height}'], foreColor='#182C42', hAlign=1, vAlign=1, wrapStrategy=2)
        style([f'A2:A{height}'], hAlign=0)
        style([f'A{i}:{last}{i}' for i in range(3, height+1, 2)], backColor='#F3F7FC')
        if b['type'] == 'chart':
            style([f'B2:B{height}'], foreColor='#007866', hAlign=0)
        style([chr(65+j+int(b['type']=='chart'))+str(i+2) for i,j in sorted(highlights(b))],
              foreColor='#116348', backColor='#D9F2E6', font={'bold':True})
        for i in range(0, len(formats), 2):
            self.api('PUT', base+'styles_batch_update', {'data':formats[i:i+2]})

    def publish(self, plan, receipt):
        # Exclusive local receipt prevents a timeout or double click creating a second document.
        path = Path(receipt)
        with path.open('x', encoding='utf8') as f:
            json.dump({'status':'creating','sha256':plan['sha256']}, f)
        result = self.api('POST','docx/v1/documents',{'title':plan['title']})
        doc = result['document']['document_id']
        state = {'status':'unverified','sha256':plan['sha256'],'document_id':doc}
        path.write_text(json.dumps(state))
        meta = self.call(['drive','metas','batch_query'],{'request_docs':[
            {'doc_type':'docx','doc_token':doc}],'with_url':True})['metas'][0]
        state['url'] = url(meta['url'])
        if not state['url'].endswith('/docx/'+doc) or meta['title'] != plan['title'] or self.root(doc):
            raise ValueError('新建文档身份不一致')
        path.write_text(json.dumps(state))
        blocks = plan['blocks']
        expected = [native(b) for b in blocks]
        offset = 0
        while offset < len(blocks):
            batch = []
            for block in expected[offset:offset+20]:
                batch.append(block)
                if block['block_type'] == 30:
                    break
            res = self.api('POST', f'docx/v1/documents/{doc}/blocks/{doc}/children',
                           {'children':batch, 'index':-1})
            if len(res['children']) != len(batch):
                raise ValueError('飞书文档写入不完整')
            offset += len(batch)
            if batch[-1]['block_type'] == 30:
                self.embed(res['children'][-1]['sheet']['token'], blocks[offset-1])
            time.sleep(.25)
        top = self.root(doc)
        if len(top) != len(expected):
            raise ValueError('飞书段落数量不一致')
        for live, target in zip(top, expected):
            if live['block_type'] != target['block_type']:
                raise ValueError('飞书段落类型不一致')
            if target['block_type'] != 30 and signature(live) != signature(target):
                raise ValueError('飞书正文或链接与预览不一致')
        state.update(status='published', blocks=len(top))
        path.write_text(json.dumps(state))
        return state


def signature(block):
    obj = next(v for v in block.values() if isinstance(v, dict) and 'elements' in v)
    return (''.join(v['text_run']['content'] for v in obj['elements']),
            [v['text_run']['text_element_style']['link']['url'] for v in obj['elements']
             if v.get('text_run',{}).get('text_element_style',{}).get('link')])


def grid(b):
    rows = [[number_string(cell) for cell in row] for row in [b['headers'], *b['rows']]]
    if b['type'] == 'chart':
        rows[0].insert(1,'效果 / 体验')
        for row in rows[1:]:
            row.insert(1, '\n'.join('—' if val=='—' else '▰'*round(float(val)/10)+'▱'*(10-round(float(val)/10))
                                     for val in row[1:3]))
    return rows


def native(block):
    if block['type'] in ('table','chart'):
        matrix = grid(block)
        if not 1 <= len(matrix[0]) <= 26:
            raise ValueError('需要拆分过宽的表格')
        return {'block_type':30, 'sheet':{'row_size':min(9,len(matrix)), 'column_size':min(9,len(matrix[0]))}}
    code, name = {'heading':(4,'heading2'), 'subheading':(5,'heading3'), 'quote':(15,'quote'),
                  'notice':(15,'quote')}.get(block['type'], (2,'text'))
    style = {'bold':True,'link':{'url':url(block['url'])}} if block['type']=='link' else {}
    return {'block_type':code, name:{'elements':[{'text_run':{'content':block['text'],'text_element_style':style}}]}}
