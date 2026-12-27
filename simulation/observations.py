"""Opt-in AEMET observations. Keep observation evidence separate from authored conditions."""
import argparse
from datetime import datetime, timezone
import json
from math import hypot,isfinite
import os
from pathlib import Path
import re
from urllib.parse import urlparse
from urllib.request import Request,build_opener,HTTPRedirectHandler

from simulation.frame import local

HOST = 'opendata.aemet.es'
CACHE = Path(__file__).parent/'UrbanX/Saved/Weather'


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None


def read(url,headers):
    uri = urlparse(url)
    if uri.scheme!='https' or uri.netloc!=HOST:
        raise ValueError('unexpected provider')
    request = Request(url,headers=headers)
    with build_opener(NoRedirect).open(request,timeout=12) as response:
        raw = response.read(2_000_001)
    if len(raw)>2_000_000:
        raise ValueError('oversize response')
    return json.loads(raw.decode('utf8',errors='replace'))


def station_code(value):
    if not isinstance(value,str) or not re.fullmatch('[A-Z0-9]{3,10}',value):
        raise ValueError('expected a station identifier')
    return value


def timestamp(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        # Conventional observations report the end of the observation interval in UTC.
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def select(records,station,at):
    if at.tzinfo is None:
        raise ValueError('timestamp must carry a UTC offset')
    choice = None
    for row in records:
        if not isinstance(row,dict) or row.get('idema')!=station:
            continue
        try:
            stamp = timestamp(row['fint'])
            lon,lat,temp = (float(row[k]) for k in ('lon','lat','ta'))
            if not (-180<=lon<=180 and -90<=lat<=90 and -80<temp<70):
                continue
            if not (-5<lon<10 and 35<lat<48):
                continue
            km = hypot(*local(lon,lat,0)[:2])/1000
            if stamp>at or km>75 or not isfinite(km):
                continue
            candidate = {'station':station,'utc':stamp.isoformat(),'distance_km':round(km,3),
                         'age_s':int((at-stamp).total_seconds()),'temperature_c':temp}
            for original,label in [('vv','wind_mps'),('prec','precipitation_interval_mm')]:
                value = row.get(original)
                if isinstance(value,(float,int)) and isfinite(value) and value>=0:
                    candidate[label]=value
            if choice is None or candidate['utc']>choice['utc']:
                choice=candidate
        except (KeyError,TypeError,ValueError,OverflowError):
            continue
    return choice


def observe(station,at,cache=CACHE,refresh=False):
    station = station_code(station)
    cache.mkdir(parents=True,exist_ok=True)
    path = cache/(station+'.json')
    try:
        records = json.loads(path.read_bytes())
        if not isinstance(records,list):
            records=[]
    except (OSError,ValueError):
        records=[]
    status = 'cache'
    if refresh:
        try:
            key = os.environ.get('AEMET_API_KEY')
            if not key:
                raise ValueError('missing private key')
            endpoint = f'https://{HOST}/opendata/api/observacion/convencional/datos/estacion/{station}'
            ref = read(endpoint,{'api_key':key,'Accept':'application/json'})
            if not isinstance(ref,dict) or ref.get('estado')!=200 or not isinstance(ref.get('datos'),str):
                raise ValueError('provider unavailable')
            batch = read(ref['datos'],{})
            if not isinstance(batch,list) or not select(batch,station,at):
                raise ValueError('no matching observation')
            # Only the necessary public fields enter the local history.
            history = {}
            for item in records+batch:
                if select([item],station,at):
                    history[item['fint']] = {k:item[k] for k in ('idema','fint','lon','lat','ta','vv','prec') if k in item}
            records = [history[k] for k in sorted(history)[-1500:]]
            tmp = path.with_suffix('.tmp')
            tmp.write_text(json.dumps(records,allow_nan=False),encoding='utf8')
            tmp.replace(path)
            status = 'fresh request'
        except (ValueError,TypeError,OSError):
            status = 'refresh unavailable, using cache'
    result = select(records,station,at)
    return dict(status=status,observation=result,mode='observed' if result and result['age_s']<=5400 else 'manual')


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('station',type=station_code)
    cli.add_argument('--refresh',action='store_true')
    cli.add_argument('--utc',type=timestamp)
    args=cli.parse_args()
    print(json.dumps(observe(args.station,args.utc or datetime.now(timezone.utc),refresh=args.refresh),indent=2))
