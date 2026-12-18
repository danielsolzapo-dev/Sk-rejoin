import csv
import datetime
import json
from .privacy import mask

def export(path,rows,fields,hidden,version):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';' if str(path).lower().endswith('.csv') else '\t')
        writer.writerow(['SK Rejoin '+version,datetime.datetime.now().isoformat(timespec='seconds')])
        writer.writerow(fields)
        for row in rows:
            values=[]
            for k in fields:
                v=row[k]
                if k=='id' and hidden:v=mask(v,'id')
                if k=='causas':v=json.dumps(v,ensure_ascii=False)
                if k=='disponibilidade' and v is not None:v=str(v).replace('.',',')
                values.append(v)
            writer.writerow(values)

