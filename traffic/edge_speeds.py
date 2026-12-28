"""Convert complete SUMO edgeData intervals to the calibration input contract."""
from argparse import ArgumentParser
import csv
from datetime import datetime, timedelta, timezone
import math
from tempfile import TemporaryDirectory
from pathlib import Path
from xml.etree import ElementTree as ET

from geospatial.integrity import digest


def convert(network, data, start, output):
    if start.tzinfo is None:
        raise ValueError('simulation epoch needs offset')
    start = start.astimezone(timezone.utc)
    limits = {}
    for e in ET.parse(network).getroot().findall('edge'):
        if e.get('function') or e.get('id').startswith(':'):
            continue
        allowed = [float(l.get('speed')) for l in e.findall('lane')
                   if 'passenger' in l.get('allow','passenger').split()
                   and 'passenger' not in l.get('disallow','').split()]
        if allowed:
            limits[e.get('id')] = max(allowed)
    revision = digest(network)
    with TemporaryDirectory(dir=output.parent) as tmp:
        pending = Path(tmp)/'speeds.csv'
        count = write_intervals(pending, data, start, limits, revision)
        if output.exists():
            raise FileExistsError(output)
        pending.replace(output)
        return count


def write_intervals(pending, data, start, limits, revision):
    previous = None
    count = 0
    with pending.open('x',encoding='utf8',newline='') as f:
        writer = csv.writer(f)
        writer.writerow(('slot','network','edge','speed_mps','free_mps'))
        for _,interval in ET.iterparse(data,events=('end',)):
            if interval.tag!='interval':
                continue
            begin, end = float(interval.get('begin')), float(interval.get('end'))
            slot = start+timedelta(seconds=begin)
            if (end-begin!=300 or begin<0 or slot.minute%5 or slot.second or slot.microsecond
                    or (previous is not None and begin<previous)):
                raise ValueError('expected ordered complete five-minute intervals')
            previous = end
            seen = set()
            for edge in interval.findall('edge'):
                key = edge.get('id')
                if key not in limits:
                    continue
                if key in seen:
                    raise ValueError('duplicate edge')
                seen.add(key)
                if not float(edge.get('sampledSeconds','0'))>0 or edge.get('speed') is None:
                    continue
                speed = float(edge.get('speed'))
                if not math.isfinite(speed) or speed<0:
                    raise ValueError('invalid mean speed')
                writer.writerow((slot.isoformat(),revision,key,speed,limits[key]))
                count += 1
            interval.clear()
    return count


if __name__=='__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('network',type=Path)
    cli.add_argument('data',type=Path)
    cli.add_argument('start',type=datetime.fromisoformat)
    cli.add_argument('output',type=Path)
    args = cli.parse_args()
    print(convert(args.network,args.data,args.start,args.output),'edge samples')
