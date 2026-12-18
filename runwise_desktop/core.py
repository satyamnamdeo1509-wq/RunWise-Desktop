"""RunWise's transparent, non-clinical running calculations (stdlib only)."""
from __future__ import annotations
from collections import defaultdict
from datetime import date, timedelta
from math import isfinite


def validate_run(day, distance_km, duration_min, rpe):
    d = date.fromisoformat(str(day))
    if d > date.today():
        raise ValueError('Run date cannot be in the future.')
    distance, duration = float(distance_km), float(duration_min)
    effort_f = float(rpe)
    if not all(isfinite(x) for x in (distance, duration, effort_f)):
        raise ValueError('Enter finite numeric values.')
    if not (0 < distance <= 200):
        raise ValueError('Distance must be greater than 0 and at most 200 km.')
    if not (0 < duration <= 1440):
        raise ValueError('Duration must be greater than 0 and at most 1,440 minutes.')
    if not effort_f.is_integer() or not 1 <= int(effort_f) <= 10:
        raise ValueError('RPE must be a whole number from 1 to 10.')
    return d.isoformat(), distance, duration, int(effort_f)


def pace(distance_km, duration_min):
    return float(duration_min)/float(distance_km) if distance_km and distance_km>0 else None


def pace_label(minutes_per_km):
    if minutes_per_km is None or not isfinite(minutes_per_km) or minutes_per_km <= 0:
        return '—'
    seconds = round(minutes_per_km * 60)
    return f'{seconds//60}:{seconds%60:02d} /km'


def training_load(duration_min, rpe):
    return float(duration_min)*int(rpe)


def change_percent(current, previous):
    return (current-previous)/previous*100 if previous>0 else None


def week_start(day):
    if isinstance(day, str):
        day = date.fromisoformat(day)
    return day - timedelta(days=day.weekday())


def weekly_summary(runs):
    """Includes zero-run calendar weeks, avoiding invalid comparisons across long gaps."""
    grouped = defaultdict(lambda: {'distance':0., 'duration':0., 'load':0., 'sessions':0, 'effort_sum':0.})
    for run in runs:
        key = week_start(run['date'])
        row = grouped[key]
        row['distance'] += float(run['distance_km'])
        row['duration'] += float(run['duration_min'])
        row['load'] += float(run['session_load'])
        row['sessions'] += 1
        row['effort_sum'] += float(run['rpe'])
    if not grouped:
        return []
    rows=[]
    cursor = min(grouped)
    end = max(grouped)
    while cursor<=end:
        x = grouped.get(cursor, {'distance':0.,'duration':0.,'load':0.,'sessions':0,'effort_sum':0.})
        rows.append({'week':cursor,'distance':x['distance'], 'duration':x['duration'],
                     'load':x['load'], 'sessions':x['sessions'],
                     'avg_rpe':x['effort_sum']/x['sessions'] if x['sessions'] else None})
        cursor += timedelta(days=7)
    return rows


def training_status(delta):
    if delta is None: return ('Not enough comparable history', 'neutral')
    if delta>30: return ('High load increase','warning')
    if delta>15: return ('Moderate load increase','caution')
    if delta<-30: return ('Large load reduction','neutral')
    return ('Stable progression','good')


def readiness(sleep_hours, soreness, energy, recent_rpe, load_change):
    """Replicates V3's illustrative readiness heuristic, not injury prediction."""
    sleep, sore, energy = float(sleep_hours),int(soreness),int(energy)
    if not (0<=sleep<=24 and 1<=sore<=10 and 1<=energy<=10):
        raise ValueError('Sleep must be 0–24 h; energy and soreness 1–10.')
    impact_sleep = (min(12., (sleep-7.5)*3+6) if sleep >= 7.5
                    else -min(22., (7.5-sleep)*6))
    components = {
        'Baseline':70.,
        'Sleep':round(impact_sleep,1),
        'Energy':round((energy-5)*3.,1),
        'Soreness':round(-(sore-3)*3.5,1),
        'Recent effort':round(-max(0.,float(recent_rpe)-6.)*2.5,1),
        'Weekly load change': -15. if load_change is not None and load_change>30 else (-7. if load_change is not None and load_change>15 else 0.)
    }
    score = int(round(min(100,max(0,sum(components.values())))))
    label = 'Ready' if score>=80 else 'Moderate' if score>=60 else 'Recovery focus'
    return score,label,components


def recommendation(load_change, score, avg_rpe, sleep=None, soreness=None):
    if load_change is None:
        reasons = ['insufficient comparable weekly workload history']
    elif load_change>15:
        reasons = [f'weekly training load increased {load_change:.1f}%']
    elif load_change<-30:
        reasons = [f'weekly training load decreased {abs(load_change):.1f}%']
    else:
        reasons = ['weekly workload is comparatively stable']
    if avg_rpe and avg_rpe>=8: reasons.append(f'recent effort is high ({avg_rpe:.1f}/10)')
    if sleep is not None and sleep<7: reasons.append(f'sleep is {sleep:.1f} hours')
    if soreness is not None and soreness>=7: reasons.append(f'soreness is elevated ({soreness}/10)')
    if score is None: action='Log a wellness check-in to calculate a readiness index.'
    elif score<60: action='Consider recovery or an easy session rather than adding training stress.'
    elif score<80: action='Keep your next session comfortable; avoid abrupt increases.'
    else: action='Recent inputs look favorable; progress gradually.'
    return 'RunWise observed ' + '; '.join(reasons) + '. ' + action


def records(runs):
    if not runs:
        return {'distance':0.,'sessions':0,'hours':0.,'longest':0.,'avg_pace':None,'best_pace':None}
    total_km=sum(float(r['distance_km']) for r in runs)
    minutes=sum(float(r['duration_min']) for r in runs)
    eligible=[pace(r['distance_km'],r['duration_min']) for r in runs if float(r['distance_km'])>=1]
    return {'distance':total_km,'sessions':len(runs),'hours':minutes/60,
            'longest':max(float(r['distance_km']) for r in runs),
            'avg_pace':minutes/total_km,'best_pace':min(eligible) if eligible else None}


def active_week_streak(runs, today=None):
    today=today or date.today()
    monday=week_start(today)
    active={week_start(r['date']) for r in runs if date.fromisoformat(r['date'])<=today}
    if monday not in active: monday-=timedelta(days=7)
    streak=0
    while monday in active:
        streak+=1
        monday-=timedelta(days=7)
    return streak


def latest_context(runs, wellness):
    weeks=weekly_summary(runs)
    current=weeks[-1] if weeks else None
    prior=weeks[-2] if len(weeks)>1 else None
    load_delta = change_percent(current['load'],prior['load']) if current and prior else None
    dist_delta = change_percent(current['distance'],prior['distance']) if current and prior else None
    status,tone=training_status(load_delta)
    latest_check=None
    if wellness:
        ordered=sorted(wellness,key=lambda r:(r['date'],r.get('id',0)))
        row=ordered[-1]
        age=(date.today()-date.fromisoformat(row['date'])).days
        if 0 <= age <= 7: latest_check=row
    if latest_check:
        sc, label,parts=readiness(latest_check['sleep_hours'],latest_check['soreness'],latest_check['energy'],
            current['avg_rpe'] if current and current['avg_rpe'] else 0.,load_delta)
    else:
        sc,label,parts=None,None,{}
    message=recommendation(load_delta,sc,current['avg_rpe'] if current else 0,
        latest_check['sleep_hours'] if latest_check else None,
        latest_check['soreness'] if latest_check else None)
    return {'weeks':weeks,'current':current,'previous':prior,'load_delta':load_delta,
            'distance_delta':dist_delta,'status':status,'tone':tone,
            'score':sc,'readiness_label':label,'breakdown':parts,
            'wellness':latest_check,'recommendation':message}
