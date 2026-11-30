"""Recompute the A3 annual reconstruction and nine-case decision from explicit inputs.

Uses only the standard library. This reproduces the aggregate workbook model,
not an independent hourly electricity or thermal simulation.
"""
from pathlib import Path
import csv
import json
import math
import argparse

HERE = Path(__file__).resolve().parent

def calculate(config):
    annual, summary = [], []
    for case in config['cases']:
        solar = case['option'] != 'A'
        rows = []
        for year in range(1, 11):
            pv = config['pv_year1_kwh'] * (1-config['pv_degradation'])**(year-1) if solar else 0.
            a2_import = case['first_import_kwh'] + (year-1)*(case['a2_ten_year_import_kwh']-10*case['first_import_kwh'])/45
            export = case['first_export_kwh'] + (pv-config['pv_year1_kwh']+a2_import-case['first_import_kwh'] if solar else 0.)
            imports = a2_import + config['controller_kwh']*solar
            op = imports*config['import_price'] - export*config['export_price'] + config['supply_aud'] + case['om_aud']
            grid_factor = config['grid_kg_kwh']+(config['grid_year10_kg_kwh']-config['grid_kg_kwh'])*(year-1)/9
            rows.append(dict(option=case['option'],year=year,pv_kwh=pv,a2_import_kwh=a2_import,
                             import_kwh=imports,export_kwh=export,operations_aud=op,
                             present_operations_aud=op/(1+config['discount_rate'])**year,
                             climate_tco2e=imports*config['grid_kg_kwh']/1000,
                             declining_grid_tco2e=imports*grid_factor/1000))
        annual.extend(rows)
        upfront = case['equipment_tco2e'] + config['survey_kwh']*config['grid_kg_kwh']/1000*solar
        result = dict(option=case['option'],capital_aud=case['capital_aud'],
                      first_import_kwh=rows[0]['import_kwh'],first_export_kwh=rows[0]['export_kwh'],
                      lcc_aud=case['capital_aud']+sum(r['present_operations_aud'] for r in rows),
                      climate_tco2e=upfront+sum(r['climate_tco2e'] for r in rows),
                      declining_grid_tco2e=upfront+sum(r['declining_grid_tco2e'] for r in rows),
                      ten_year_import_kwh=sum(r['import_kwh'] for r in rows),
                      weeks=case['weeks'],reserve_h=case['reserve_h'])
        for key, reference in [('lcc_aud','reference_lcc_aud'),('climate_tco2e','reference_climate_tco2e')]:
            if not math.isclose(result[key],case[reference],abs_tol=1e-6):
                raise ValueError(f"Workbook reconciliation failed: {case['option']} {key}")
        summary.append(result)
    keys = ['lcc_aud','climate_tco2e','capital_aud','ten_year_import_kwh','weeks','reserve_h']
    weights = [.35,.20,.10,.10,.15,.10]
    variants = []
    for family, case in enumerate(summary,1):
        for sub, uplift in enumerate((0,.10,.15),1):
            r = {k:case[k] for k in keys}
            r.update(id=f'{family}.{sub}',family=family,uplift=uplift)
            r['capital_aud'] *= 1+uplift
            r['lcc_aud'] += case['capital_aud']*uplift
            variants.append(r)
    for r in variants:
        score = 0.
        for key, weight in zip(keys,weights):
            lo, hi = min(v[key] for v in variants), max(v[key] for v in variants)
            value = (r[key]-lo)/(hi-lo) if hi!=lo else 0.
            if key != 'reserve_h': value = 1-value if hi!=lo else 0.
            score += value*weight
        r['score'] = score
    return annual,summary,variants

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=HERE/'generated')
    args = parser.parse_args()
    config = json.loads((HERE/'inputs.json').read_text())
    annual,summary,variants = calculate(config)
    args.output.mkdir(parents=True,exist_ok=True)
    for name,rows in [('annual',annual),('summary',summary),('variants',variants)]:
        with (args.output/(name+'.csv')).open('w',newline='') as f:
            writer = csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    print(json.dumps(summary,indent=2))
    print('Selected base screening case:',max(variants,key=lambda r:r['score'])['id'])

if __name__ == '__main__':main()
