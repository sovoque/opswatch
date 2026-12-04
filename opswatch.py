"""Replay order events and report overdue fulfilment and lifecycle anomalies."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

TYPES={'paid','production_started','shipped','delivered','refunded'}

def timestamp(value):
    dt=datetime.fromisoformat(value)
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError('timestamps require an explicit UTC offset')
    return dt.astimezone(timezone.utc)

def analyze(events, now, shipping_hours=72, delivery_hours=168):
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError('now must have an explicit offset')
    if type(shipping_hours) is not int or shipping_hours<=0 or type(delivery_hours) is not int or delivery_hours<=0:
        raise ValueError('SLA hours must be positive integers')
    issues=[]
    def issue(order,code,**extra):
        issues.append({'order':order,'code':code,**extra})
    indexed={}
    for event in events:
        if not isinstance(event,dict) or not all(isinstance(event.get(k),str) and event[k] for k in ('id','order','type','at')):
            raise ValueError('event requires id, order, type and timestamp')
        if event['type'] not in TYPES:
            raise ValueError('unknown event type: '+event['type'])
        e={k:event[k] for k in ('id','order','type','at')}
        e['at']=timestamp(e['at'])
        if e['id'] in indexed and indexed[e['id']]!=e:
            raise ValueError('conflicting event ID: '+e['id'])
        indexed[e['id']]=e
    orders={}
    priority={'paid':0,'production_started':1,'shipped':2,'delivered':3,'refunded':4}
    for e in sorted(indexed.values(),key=lambda e:(e['at'],priority[e['type']],e['id'])):
        if e['at']>now:
            continue
        order,kind=e['order'],e['type']
        history=orders.setdefault(order,{})
        if kind in history:
            issue(order,'repeated_'+kind,event=e['id'])
            continue
        if kind!='paid' and 'paid' not in history:
            issue(order,'event_before_payment',event=e['id'],type=kind)
        if kind=='delivered' and 'shipped' not in history:
            issue(order,'delivery_without_shipment',event=e['id'])
        if kind in {'production_started','shipped'} and 'refunded' in history:
            issue(order,'fulfilment_after_refund',event=e['id'])
        history[kind]=e['at']
    for order,h in sorted(orders.items()):
        if 'refunded' in h or 'delivered' in h:
            continue
        if 'paid' in h and 'shipped' not in h:
            deadline=h['paid']+timedelta(hours=shipping_hours)
            if now>deadline:
                issue(order,'shipping_overdue',due=deadline.isoformat())
        if 'shipped' in h:
            deadline=h['shipped']+timedelta(hours=delivery_hours)
            if now>deadline:
                issue(order,'delivery_overdue',due=deadline.isoformat())
    return {'as_of':now.astimezone(timezone.utc).isoformat(),'orders_seen':len(orders),
            'issues':sorted(issues,key=lambda x:(x['order'],x['code'],x.get('event','')))}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('events',type=Path)
    p.add_argument('--as-of',required=True)
    p.add_argument('--shipping-hours',type=int,default=72)
    p.add_argument('--delivery-hours',type=int,default=168)
    a=p.parse_args()
    try:
        events=[json.loads(line) for line in a.events.read_text().splitlines() if line.strip()]
        report=analyze(events,timestamp(a.as_of),a.shipping_hours,a.delivery_hours)
        print(json.dumps(report,indent=2))
        return int(bool(report['issues']))
    except (ValueError,TypeError,OSError) as exc:
        p.exit(2,f'Cannot analyze: {exc}\n')

if __name__=='__main__':
    raise SystemExit(main())
