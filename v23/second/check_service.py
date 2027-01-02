"""No network or credential needed."""
import service as s, tempfile, pathlib,unittest
from unittest.mock import patch
def fixed(pkt,raw):
    return s.review(pkt,lambda prompt:(raw,{'code':'ok'}))
class Test(unittest.TestCase):
    def setUp(self):
        self.pkt=dict(kind=0,text='本件实物已隔离并登记，旧凭证被撤销',counter=True,local='查')
    def test_review(self):
        with self.assertRaises(ValueError):fixed(self.pkt,['1111','原文不存在','复验'])
        with self.assertRaises(ValueError):fixed(dict(kind=2,text='https://example.com/abc'),None)
        q=iter([['1111','实物已隔离','隔离登记'],['有反证','旧凭证被撤销']])
        r=s.review(self.pkt,lambda prompt:(next(q),{'code':'ok'}))
        self.assertEqual(len(r['receipts']),2);self.assertFalse(r['approved'])
    def test_guard(self):
        packet=dict(self.pkt,method='guard')
        case=iter(['齐',['1111','实物已隔离']])
        r=s.review(packet,lambda text:(next(case),{'code':'ok'}))
        self.assertEqual(r['review'],['1111','实物已隔离'])
        self.assertEqual(len(r['receipts']),2)
        self.assertEqual(len(fixed(dict(packet,counter=False),'齐')['receipts']),1)
        self.assertEqual(len(fixed(packet,'缺')['receipts']),1)
        case=iter(['齐',['1111','不在当前原文']])
        with self.assertRaises(ValueError):s.review(packet,lambda text:(next(case),{'code':'ok'}))
    def test_statement(self):
        q=iter(['齐','未满足'])
        r=s.review(dict(self.pkt,method='statement'),lambda prm:(next(q),{'code':'ok'}))
        self.assertEqual(r['claim'][1],self.pkt['text']);self.assertEqual(r['ref'][0],'有反证')
        self.assertFalse(r['approved'])
        with self.assertRaises(ValueError): fixed(dict(self.pkt,method='statement'),'unexpected')
    def test_unknown_and_cache(self):
        with tempfile.TemporaryDirectory()as t,patch.dict(s.os.environ,OPC_KEY='offline-stub'),patch.object(s,'price_check'),patch.object(s,'official')as stub:
            cli=s.Client(.1,pathlib.Path(t))
            stub.side_effect=TimeoutError()
            with self.assertRaises(TimeoutError):cli('unsettled')
            with self.assertRaisesRegex(RuntimeError,'禁止重发'):cli('unsettled')
            stub.side_effect=None
            stub.return_value={'model':s.SKU,'usage':{'prompt_tokens':38,'completion_tokens':23},'id':'demo-only','choices':[{'finish_reason':'stop','message':{'content':'[["齐","本件","原件"]]'}}]}
            self.assertFalse(cli('cached')[1]['cache']);self.assertTrue(cli('cached')[1]['cache'])
            self.assertEqual(stub.call_count,2)
            with self.assertRaisesRegex(RuntimeError,'预算不足'):cli('x'*100000)
    def test_price(self):
        with patch.object(s,'official',return_value={'data':[{'id':'other'}]}):
            with self.assertRaises(RuntimeError):s.price_check()
if __name__=='__main__':unittest.main()