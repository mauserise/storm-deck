"""Downloads the scanned surfaces, the sky and the small objects of the film from Poly Haven (CC0) into assets/. Run once; the results are committed.
python -m pipeline.fetch            everything that is missing, in parallel"""
import concurrent.futures as cf, json, pathlib, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1] / 'assets'
SURFACES = {'metal_plate_02': '2k', 'metal_plate': '2k', 'rusty_metal_02': '2k', 'rusty_metal_03': '2k', 'rusty_metal_04': '2k', 'green_metal_rust': '2k'}
SKIES = {'overcast_soil_puresky': '4k'}
OBJECTS = {'lifebuoy': '1k', 'barrel_03': '1k', 'industrial_wall_lamp': '1k', 'utility_box_01': '1k', 'old_tyre': '1k',
           'fire_hydrant': '1k', 'garden_hose_wall_mounted_01': '1k', 'exterior_aircon_unit': '1k'}

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'storm-pipeline'}), timeout=120).read()

def save(url, dst):
    if dst.exists():
        return 0
    data = get(url); dst.parent.mkdir(parents=True, exist_ok=True); dst.write_bytes(data); return len(data)

def files(name):
    return json.loads(get('https://api.polyhaven.com/files/' + name))

def wanted():
    for n, k in SURFACES.items():
        f = files(n)
        for key, short in (('Diffuse', 'col'), ('nor_gl', 'nor'), ('Rough', 'rough')):
            yield f[key][k]['jpg']['url'], ROOT / 'surfaces' / f'{n}_{short}.jpg'
    for n, k in SKIES.items():
        yield files(n)['hdri'][k]['hdr']['url'], ROOT / 'sky' / f'{n}.hdr'
    for n, k in OBJECTS.items():
        g = files(n)['gltf'][k]['gltf']; d = ROOT / 'objects' / n
        yield g['url'], d / f'{n}.gltf'
        for rel, x in g['include'].items():
            yield x['url'], d / rel

def marks():
    """Container lettering, white on black. Names are ours: no real shipping line."""
    from PIL import Image, ImageDraw, ImageFont
    bold = lambda n: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n); d = ROOT / 'marks'; d.mkdir(parents=True, exist_ok=True)
    for file, w, big, code in (('long_a', 2048, 'STORMLINE', 'SDKU 482915 3'), ('long_b', 2048, 'GEMBANI', 'GMBU 730664 8'), ('long_c', 2048, '', 'GMBU 318840 1'), ('short_a', 1024, '', 'SDKU 115207 0'), ('short_b', 1024, 'GEMBANI', 'GMBU 204881 5')):
        i = Image.new('L', (w, 436), 0); a = ImageDraw.Draw(i); a.text((w - 60, 34), code, 255, bold(40), anchor='ra'); a.text((w - 60, 84), '45G1' if w > 1500 else '22G1', 255, bold(34), anchor='ra')
        if big:
            a.text((w * .44, 230), big, 255, bold(190 if w > 1500 else 120), anchor='mm')
        for k, line in enumerate(('MAX. GROSS  30 480 KG', 'TARE   3 980 KG', 'NET  26 500 KG', 'CU. CAP.  67.7 CU.M')):
            a.text((70, 300 + k * 26), line, 255, bold(18))
        i.save(d / f'{file}.png')

if __name__ == '__main__':
    marks()
    with cf.ThreadPoolExecutor(8) as ex:
        n = list(ex.map(lambda a: save(*a), wanted()))
    print(f'{len(n)} files, {sum(n) / 1e6:.0f} MB downloaded,', round(sum(p.stat().st_size for p in ROOT.rglob('*') if p.is_file()) / 1e6), 'MB in assets/')
