"""Chronological evaluation of categorical traffic labels, never inferred demand."""
from collections import Counter, defaultdict
import csv
from datetime import datetime, timedelta, timezone

from simulation.frame import MADRID, madrid_utc

STEP = timedelta(minutes=5)
CLASSES = (1, 2, 3, 4, 5)


def observations(paths):
    """Read only the current category. Reject conflicting station-slot records."""
    result = {}
    for path in paths:
        with path.open(encoding='utf-8-sig') as f:
            for row in csv.reader(f, delimiter='#'):
                if not row:
                    continue
                key, stamp, actual, _forecast = row
                key, actual = int(key), int(actual)
                if key < 1 or actual not in range(7) or len(stamp)!=14:
                    raise ValueError('invalid section state')
                instant = madrid_utc(datetime.strptime(stamp,'%Y%m%d%H%M%S'))
                slot = instant.replace(minute=instant.minute//5*5,second=0)
                if result.setdefault((slot,key),actual)!=actual:
                    raise ValueError('conflicting observation in five-minute bin')
    return result


def speeds(path, network_sha):
    """Input is a five-minute mean per edge, in m/s, from a versioned SUMO run."""
    result = {}
    if not path:
        return result
    with path.open(encoding='utf-8-sig') as file:
        for row in csv.DictReader(file):
            instant = datetime.fromisoformat(row['slot'])
            if instant.tzinfo is None or instant.minute%5 or instant.second or instant.microsecond:
                raise ValueError('need offset-aware slot start')
            instant = instant.astimezone(timezone.utc)
            if row['network']!=network_sha:
                raise ValueError('network revision mismatch')
            key = instant, row['edge']
            speed, free = float(row['speed_mps']), float(row['free_mps'])
            if key in result or not (0<=speed<=100 and 0<free<=100):
                raise ValueError('duplicate or invalid speed')
            result[key] = min(1.,speed/free)
    return result


def align(mapping, obs, simulated, start, end):
    """End exclusive. Do not replace a missing edge with free flow or a stop."""
    if not (start.tzinfo and end.tzinfo):
        raise ValueError('timezone required')
    start, end = [t.astimezone(timezone.utc) for t in (start,end)]
    if not timedelta(0)<end-start<=timedelta(days=366) or any(
            t.minute%5 or t.second or t.microsecond for t in (start,end)):
        raise ValueError('expected an aligned window up to one year')
    rows, gaps, counts = [], [], Counter()
    for sid, row in mapping.items():
        if not row['edges']:
            continue
        lengths = {x['edge']:x['length_m'] for x in row['candidates'] if x['edge'] in row['edges']}
        t = start
        while t < end:
            cat = obs.get((t,sid))
            counts['expected'] += 1
            if cat is None or cat==0:
                reason = 'missing' if cat is None else 'no_data'
            elif cat==6:
                reason = 'closure'
            elif row['state']!='reviewed':
                reason = 'pending_review'
            elif not all((t,edge) in simulated for edge in lengths):
                reason = 'missing_speed'
            else:
                ratio = sum(simulated[t,edge]*length for edge,length in lengths.items())/sum(lengths.values())
                rows.append((t.astimezone(MADRID),sid,round(100*(1-ratio)),cat))
                reason = 'paired'
            counts[reason] += 1
            if reason!='paired':
                if gaps and gaps[-1]['segment']==sid and gaps[-1]['reason']==reason and gaps[-1]['until']==t.isoformat():
                    gaps[-1]['until'] = (t+STEP).isoformat()
                else:
                    gaps.append(dict(segment=sid,reason=reason,start=t.isoformat(),until=(t+STEP).isoformat()))
            t += STEP
    return rows, dict(counts), gaps


def fit(train):
    # Dynamic programming over speed loss in percentage points. Minimize training
    # misclassification with nondecreasing labels. Unseen bins inherit the lower class.
    histogram = Counter((loss,label) for _,_,loss,label in train)
    possible = sorted({label for _,_,_,label in train})
    if not possible:
        raise ValueError('no training data')
    costs = {k:(0,[]) for k in possible}
    for loss in range(101):
        step = {}
        for k in possible:
            cost, history = min(costs[j] for j in possible if j<=k)
            step[k] = (cost-histogram[loss,k],history+[k])
        costs = step
    return min(costs.values())[1]


def scores(samples):
    matrix = [[0]*5 for _ in CLASSES]
    for actual, predicted in samples:
        matrix[actual-1][predicted-1] += 1
    n = sum(map(sum,matrix))
    diagonal = [row[i] for i,row in enumerate(matrix)]
    return dict(n=n, confusion=matrix, agreement=sum(diagonal)/n if n else None,
                support=list(map(sum,matrix)),
                recall=[d/sum(row) if sum(row) else None for row,d in zip(matrix,diagonal)])


def evaluate(rows, cutoff):
    """Freeze the Madrid calendar split before either estimator sees the data."""
    train = [x for x in rows if x[0].date()<cutoff]
    test = [x for x in rows if x[0].date()>=cutoff]
    result = dict(cutoff=cutoff.isoformat(),train=len(train),test=len(test),classes=CLASSES,
                  training_days=len({x[0].date() for x in train}),test_days=len({x[0].date() for x in test}))
    if result['training_days']<2 or not test or len({r[-1] for r in train})<2:
        return dict(result,status='insufficient',model=scores([]),baseline=scores([]),errors={})
    rule = fit(train)
    hours, global_counts = defaultdict(Counter), Counter()
    for t,_,_,cat in train:
        hours[t.hour][cat] += 1
        global_counts[cat] += 1
    def majority(counter):
        return max(CLASSES,key=lambda k:counter[k])
    baseline = [majority(hours[t.hour] or global_counts) for t,_,_,_ in test]
    estimates = [rule[loss] for _,_,loss,_ in test]
    truth = [cat for _,_,_,cat in test]
    errors = defaultdict(lambda:dict(n=0,model_errors=0,baseline_errors=0))
    for (_,sid,_,cat),a,b in zip(test,estimates,baseline):
        errors[sid]['n'] += 1
        errors[sid]['model_errors'] += int(cat!=a)
        errors[sid]['baseline_errors'] += int(cat!=b)
    return dict(result,status='scored',model=scores(zip(truth,estimates)),
                baseline=scores(zip(truth,baseline)),errors=dict(errors),
                loss_to_class=rule, hour_to_class={h:majority(hours[h] or global_counts) for h in range(24)})
