#!/usr/bin/env python3
import argparse, csv, json, statistics
from collections import defaultdict
from datetime import datetime
from pathlib import Path

def parse_args():
    p=argparse.ArgumentParser(description='Пространственно-временной анализ продуктивности угодий по данным БАС и агроиндикаторам')
    p.add_argument('--input', default='productivity_observations.csv')
    p.add_argument('--output-dir', default='results')
    return p.parse_args()

def read_csv(path: Path):
    with path.open('r', encoding='utf-8') as f:
        reader=csv.DictReader(f)
        rows=[]
        for row in reader:
            rows.append({'zone_id':row['zone_id'],'date':row['date'],'season':row['season'],'lat':float(row['lat']),'lon':float(row['lon']),'ndvi':float(row['ndvi']),'soil_moisture':float(row['soil_moisture']),'canopy_temp':float(row['canopy_temp']),'pest_risk':float(row['pest_risk']),'yield_estimate':float(row['yield_estimate'])})
        if not rows: raise ValueError('Входной CSV пуст')
        return rows

def minmax(rows,key):
    vals=[r[key] for r in rows]
    return min(vals), max(vals)

def scale(v,vmin,vmax):
    return 0.5 if abs(vmax-vmin)<1e-12 else (v-vmin)/(vmax-vmin)

def build_scores(rows):
    ndvi_min,ndvi_max=minmax(rows,'ndvi'); moist_min,moist_max=minmax(rows,'soil_moisture'); yield_min,yield_max=minmax(rows,'yield_estimate'); pest_min,pest_max=minmax(rows,'pest_risk')
    for r in rows:
        ndvi_score=scale(r['ndvi'],ndvi_min,ndvi_max); moisture_score=scale(r['soil_moisture'],moist_min,moist_max); yield_score=scale(r['yield_estimate'],yield_min,yield_max); pest_score=1.0-scale(r['pest_risk'],pest_min,pest_max); temp_stress=max(0.0,abs(r['canopy_temp']-26.0)/12.0); temp_score=max(0.0,1.0-temp_stress)
        r['productivity_index']=round(0.34*ndvi_score+0.22*moisture_score+0.24*yield_score+0.10*pest_score+0.10*temp_score,4)
    return rows

def aggregate_zone_season(rows):
    groups=defaultdict(list)
    for r in rows: groups[(r['zone_id'],r['season'])].append(r)
    result=[]
    for (zone_id,season),items in sorted(groups.items()):
        result.append({'zone_id':zone_id,'season':season,'lat':round(statistics.mean(x['lat'] for x in items),7),'lon':round(statistics.mean(x['lon'] for x in items),7),'avg_ndvi':round(statistics.mean(x['ndvi'] for x in items),3),'avg_soil_moisture':round(statistics.mean(x['soil_moisture'] for x in items),1),'avg_canopy_temp':round(statistics.mean(x['canopy_temp'] for x in items),1),'avg_pest_risk':round(statistics.mean(x['pest_risk'] for x in items),2),'avg_yield_estimate':round(statistics.mean(x['yield_estimate'] for x in items),2),'productivity_index':round(statistics.mean(x['productivity_index'] for x in items),4),'samples':len(items)})
    return result

def season_sort_key(name):
    try: return datetime.strptime(name+'-01','%Y-%m')
    except ValueError: return datetime.max

def classify_zone(history):
    ordered=sorted(history,key=lambda x: season_sort_key(x['season'])); indices=[x['productivity_index'] for x in ordered]; avg_index=statistics.mean(indices); spread=max(indices)-min(indices) if len(indices)>1 else 0.0; trend=indices[-1]-indices[0] if len(indices)>1 else 0.0
    if avg_index>=0.68 and abs(trend)<=0.05 and spread<=0.12: status,decision,priority='стабильно продуктивная','Поддерживать текущую технологию и использовать участок как эталон стабильной продуктивности','низкий'
    elif trend>=0.10 and avg_index>=0.50: status,decision,priority='улучшающаяся','Продолжить текущие мероприятия и проверить факторы, обеспечившие рост продуктивности','средний'
    elif trend<=-0.10: status,decision,priority='деградирующая','Провести детальное обследование, уточнить причины снижения и запланировать корректирующие мероприятия','высокий'
    elif avg_index<0.45: status,decision,priority='низкопродуктивная','Назначить приоритетный анализ почвенно-агрохимических и технологических факторов участка','высокий'
    elif spread>=0.18: status,decision,priority='нестабильная','Усилить мониторинг и проверить неоднородность условий в разные периоды наблюдений','средний'
    else: status,decision,priority='условно стабильная','Продолжать мониторинг и использовать данные для уточнения зонального управления','средний'
    return {'zone_id':ordered[0]['zone_id'],'lat':ordered[-1]['lat'],'lon':ordered[-1]['lon'],'mean_productivity_index':round(avg_index,4),'trend':round(trend,4),'variability':round(spread,4),'status':status,'priority':priority,'decision':decision,'seasons':len(ordered)}

def aggregate_zone_status(rows):
    groups=defaultdict(list)
    for row in rows: groups[row['zone_id']].append(row)
    return [classify_zone(history) for _,history in sorted(groups.items())]

def aggregate_season_summary(rows):
    groups=defaultdict(list)
    for row in rows: groups[row['season']].append(row)
    result=[]
    for season,items in sorted(groups.items(), key=lambda kv: season_sort_key(kv[0])):
        values=[x['productivity_index'] for x in items]
        result.append({'season':season,'zones':len(items),'mean_productivity_index':round(statistics.mean(values),4),'min_productivity_index':round(min(values),4),'max_productivity_index':round(max(values),4),'stdev_productivity_index':round(statistics.pstdev(values),4)})
    return result

def color_by_status(status):
    return {'стабильно продуктивная':'#2d7a46','улучшающаяся':'#4c9a5c','деградирующая':'#b84a3a','низкопродуктивная':'#8b5e1a','нестабильная':'#7562c8','условно стабильная':'#2f6f8f'}.get(status,'#5d6b73')

def build_gis_json(rows, out_path: Path):
    payload={'project':'Пространственно-временной анализ продуктивности угодий','generated_layers':[{'layer_name':'productivity_status','type':'point','features':[{'zone_id':row['zone_id'],'lat':row['lat'],'lon':row['lon'],'status':row['status'],'priority':row['priority'],'mean_productivity_index':row['mean_productivity_index'],'trend':row['trend'],'variability':row['variability'],'style':{'color':color_by_status(row['status']),'radius':8 if row['priority']=='высокий' else 6},'decision':row['decision']} for row in rows]}]}
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')

def write_csv(rows, out_path: Path):
    if not rows: return
    with out_path.open('w', encoding='utf-8', newline='') as f:
        writer=csv.DictWriter(f, fieldnames=list(rows[0].keys())); writer.writeheader(); writer.writerows(rows)

def main():
    args=parse_args(); input_path=Path(args.input); output_dir=Path(args.output_dir); output_dir.mkdir(parents=True, exist_ok=True)
    raw_rows=read_csv(input_path); scored_rows=build_scores(raw_rows); zone_season_rows=aggregate_zone_season(scored_rows); zone_status_rows=aggregate_zone_status(zone_season_rows); season_summary_rows=aggregate_season_summary(zone_season_rows)
    write_csv(scored_rows, output_dir/'scored_observations.csv'); write_csv(zone_season_rows, output_dir/'zone_season_summary.csv'); write_csv(zone_status_rows, output_dir/'zone_status.csv'); write_csv(season_summary_rows, output_dir/'season_summary.csv'); build_gis_json(zone_status_rows, output_dir/'gis_layers.json')
    report={'project':'Пространственно-временной анализ продуктивности угодий с данными БАС и агроиндикаторами','input_rows':len(scored_rows),'zones':len(zone_status_rows),'seasons':len(season_summary_rows),'high_priority_zones':sum(1 for r in zone_status_rows if r['priority']=='высокий'),'mean_productivity_index':round(statistics.mean(r['mean_productivity_index'] for r in zone_status_rows),4)}
    (output_dir/'analysis_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Готово')
    print(f'Входных наблюдений: {len(scored_rows)}')
    print(f'Зон: {len(zone_status_rows)}')
    print(f'Сезонов: {len(season_summary_rows)}')
    print(f'Результаты: {output_dir.resolve()}')

if __name__ == '__main__':
    main()
