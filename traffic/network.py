"""Reproducible limited traffic experiment. Never enable arbitrary city routing."""
from argparse import ArgumentParser
from pathlib import Path
import json
import subprocess
import xml.etree.ElementTree as ET

from geospatial.integrity import digest, ROOT

ROUTES = {
    'arago': ['1408524841#1', '1408524842#2', '1408524843#3', '1408524843#4'],
    'bruc': ['483469230#2', '483469230#6', '483469230#8'],
    'cycle': ['1025549398#6','1025549398#7','1025549398#9','1025549398#10'],
}
SIGNALS = {'arago':'3184416461', 'bruc':'3184416491'}
CLASSES = dict(car='passenger', ev='passenger', taxi='taxi', scooter='moped',
               motorcycle='motorcycle', bike='bicycle', van='delivery', truck='truck',
               bus='bus', emergency='emergency')


def allowed(kind):
    if kind == 'bike':
        return ('cycle',)
    if kind in ('bus', 'truck', 'emergency', 'van'):
        return ('arago',)
    return ('arago', 'bruc')


def build(source, output):
    import sumolib
    if digest(source) != json.loads((ROOT/'inputs/sources.json').read_bytes())[4]['checksum']:
        raise ValueError('expected the pinned 04 OSM export')
    output.mkdir(exist_ok=False)
    dest = output/'eix.net.xml'
    cmd = ['netconvert','--osm-files',str(source),'--output-file',str(dest),
           '--output.original-names','--proj','+proj=utm +zone=31 +ellps=GRS80 +units=m +no_defs',
           '--tls.guess','false','--osm.bike-access','--osm.sidewalks','--geometry.remove',
           '--junctions.join','--tls.join','--no-turnarounds','--keep-edges.in-geo-boundary',
           '2.165,41.3913,2.175,41.3987']
    with (output/'conversion.log').open('w') as log:
        subprocess.run(cmd, stdout=log, stderr=log, check=True)
    net = sumolib.net.readNet(str(dest), withPrograms=True)
    tls = {}
    for name, fragment in SIGNALS.items():
        signal, = [t for t in net.getTrafficLights() if fragment in t.getID()]
        program = signal.getPrograms()['0']
        tls[name] = dict(id=signal.getID(), synthetic=True,
                         phases=[[p.duration,p.state] for p in program.getPhases()])
        if not any(lane.getEdge().getID() in ROUTES[name] for lane,_,_ in signal.getConnections()):
            raise ValueError('signal mismatch')
    lanes = {}
    for edge in net.getEdges():
        for lane in edge.getLanes():
            lanes[lane.getID()] = dict(ways=lane.getParam('origId','').split(), speed_mps=lane.getSpeed(),
                                        stop_candidate_xy=lane.getShape()[-1])
    for kind, cls in CLASSES.items():
        for route in allowed(kind):
            edges = [net.getEdge(key) for key in ROUTES[route]]
            for edge in edges:
                if not edge.allows(cls) or not all(lanes[l.getID()]['ways'] for l in edge.getLanes()):
                    raise ValueError((kind,edge.getID()))
                if route!='cycle' and abs(edge.getSpeed()*3.6-{'bruc':30,'arago':50}[route])>.1:
                    raise ValueError('speed mismatch')
            for src,dst in zip(edges,edges[1:]):
                if not any(c.getFromLane().allows(cls) and c.getToLane().allows(cls)
                           for c in src.getOutgoing().get(dst,[])):
                    raise ValueError('invalid connection '+kind+' '+src.getID())
    location = ET.parse(dest).find('location')
    facts = dict(lanes=lanes, signals=tls, source=digest(source), approved=False,
                 network=digest(dest), projection=location.get('projParameter'),
                 offset=net.getLocationOffset(), routes=ROUTES)
    (output/'network.json').write_text(json.dumps(facts,sort_keys=True),encoding='utf8')
    print(len(lanes),'lanes',len(net.getEdges()),'edges, two synthetic signal controllers checked')


if __name__ == '__main__':
    cli = ArgumentParser()
    cli.add_argument('osm', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    build(args.osm,args.output)
