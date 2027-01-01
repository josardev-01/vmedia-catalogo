import json
import unittest
from unittest.mock import patch
import latino
from publish import validate, path

class Cine(unittest.TestCase):
    def test_publicacion(self):
        d=json.loads(path.read_bytes())
        validate(d)
        self.assertEqual(len(d['items']),len({x['url'] for x in d['items']}))
        for x in d['items']:
            if x['provider'] in ('cinetecacl','cinear_publico'):
                self.assertGreaterEqual(int(x['quality'][:-1]),720)
                self.assertGreaterEqual(x['duration'],3600)
                self.assertEqual(x['lang'],'Latino')

    def test_recientes(self):
        import recientes
        approved=list(recientes.approved())
        self.assertGreater(len(approved),10)
        validate({'items':approved})
        for film in approved:
            self.assertGreaterEqual(film['year'],2010)
            self.assertGreaterEqual(film['duration'],3600)
            self.assertGreaterEqual(int(film['quality'][:-1]),720)
        with self.assertRaises(ValueError):
            validate({'items':[dict(approved[0],quality='480p')]})
        with self.assertRaises(ValueError):
            recientes.media_url('carpeta','../privado.mp4')
        with patch('recientes.get',return_value='{"metadata":{"access-restricted-item":"true"}}'):
            with self.assertRaises(ValueError):
                recientes.verify('carpeta')

    def test_sin_tokens(self):
        d=json.loads(path.read_bytes())
        for url in ('https://mdstrm.com/video/test.m3u8?token=x','https://archive.org/download/no.mp4','https://otro.test/v.mp4'):
            with self.assertRaises(ValueError):
                validate({'items':[dict(d['items'][0],url=url)]})

    def test_catalogo(self):
        uid='1'*24
        ficha='<strong>Duración:</strong> 75 minutos <strong>Idioma:</strong> Español <iframe src="//mdstrm.com/embed/'+uid+'">'
        block='<div class="peli-titulo">Una película</div> Año: </strong>1990'
        link='https://mdstrm.com/video/'+uid+'.m3u8'
        def responses(height):
            return [ficha,link,'RESOLUTION=1280x'+str(height)+'\nhttps://a.cdn.mdstrm.com/v.m3u8',
                    '#EXTM3U\n#EXTINF:4500,\nhttps://a.cdn.mdstrm.com/1.ts\n#EXT-X-ENDLIST',b'G',b'G']
        with patch('latino.get',side_effect=responses(720)):
            self.assertEqual(latino.chile(('obra',block))['url'],link)
        with patch('latino.get',side_effect=responses(480)):
            self.assertIsNone(latino.chile(('obra',block)))
        with patch('latino.get',return_value=ficha+' Solo en Chile'):
            self.assertIsNone(latino.chile(('obra',block)))
        self.assertFalse(latino.allowed('https://mdstrm.com.otro.test/a'))

if __name__=='__main__':
    unittest.main()

