"""Prepare private or reviewed release playground assets from an exact wheel."""
import argparse,hashlib,json,shutil,re,zipfile
from pathlib import Path
from email.parser import BytesParser

# Keep a strict uncompressed budget as versioned catalogs grow.
MAX_WHEEL_BYTES=8*1024*1024
MAX_MEMBER_BYTES=2*1024*1024

def main():
 p=argparse.ArgumentParser();p.add_argument('--wheel',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--wheel-url',help='optional exact files.pythonhosted.org wheel URL after verified publication');a=p.parse_args()
 wheel=a.wheel.resolve(strict=True)
 if not wheel.is_file() or wheel.stat().st_size>5*1024*1024:p.error('wheel must be a regular file of at most 5 MiB')
 if not re.fullmatch(r'docflags-[A-Za-z0-9_.-]+\.whl',wheel.name):p.error('invalid DocFlags wheel filename')
 with zipfile.ZipFile(wheel) as z:
  names=z.namelist()
  if (len(names)>128 or len(set(names))!=len(names) or sum(m.file_size for m in z.infolist())>MAX_WHEEL_BYTES or any(m.file_size>MAX_MEMBER_BYTES for m in z.infolist())):p.error('unsafe wheel member count or size')
  metadata=[n for n in names if n.endswith('.dist-info/METADATA')]
  if len(metadata)!=1 or z.getinfo(metadata[0]).file_size>256*1024:p.error('wheel must contain exactly one bounded METADATA file')
  info=BytesParser().parsebytes(z.read(metadata[0]));version=info['Version']
  if info['Name']!='docflags' or not version or not re.fullmatch(r'\d+\.\d+\.\d+(?:\.dev\d+)?',version) or wheel.name!=f'docflags-{version}-py3-none-any.whl':p.error('wheel metadata/name mismatch')
  names=z.namelist();dist=f'docflags-{version}.dist-info/'
  permitted={n for n in names if re.fullmatch(r'docflags(?:_[a-z0-9_]+)?\.py',n)}|{dist+n for n in ('METADATA','WHEEL','entry_points.txt','top_level.txt','RECORD','licenses/LICENSE')}
  if set(names)!=permitted or not {'docflags.py','docflags_presets.py','docflags_review.py'}<=set(names):p.error('unsafe or incomplete wheel member set')
 dest=a.output_dir;dest.mkdir(parents=True,exist_ok=True)
 source=Path(__file__).resolve().parents[1]/'docs'
 if source.resolve()!=dest.resolve():
  for name in ('index.html','playground.mjs','playground-report.mjs','github-readme.mjs','llms.txt','sitemap.xml'):shutil.copy2(source/name,dest/name)
 if a.wheel_url:
  if not re.fullmatch(r'https://files\.pythonhosted\.org/packages/[A-Za-z0-9/_.-]+\.whl',a.wheel_url) or not a.wheel_url.endswith('/'+wheel.name):p.error('wheel URL must be the exact Python-hosted package file')
  url=a.wheel_url
 else:
  assets=dest/'assets';assets.mkdir(exist_ok=True);shutil.copy2(wheel,assets/wheel.name);url='./assets/'+wheel.name
 config={'schema':1,'version':version,'wheel':url,'sha256':hashlib.sha256(wheel.read_bytes()).hexdigest()}
 (dest/'playground-config.json').write_text(json.dumps(config,indent=2)+'\n');print(config)
if __name__=='__main__':main()
