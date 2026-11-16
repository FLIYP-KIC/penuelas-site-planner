from pathlib import Path
import json, numpy as np, pymupdf as fitz, base64, csv
from pyproj import Transformer
from shapely.geometry import Polygon
P=Path('/Users/foleyfamily/Documents/Penuelas Plans/Sagrado-Corazon-II-Full-Build'); T=Transformer.from_crs(4326,32161,always_xy=True); Inv=Transformer.from_crs(32161,4326,always_xy=True)
lots=json.loads((P/'lots-181-207.json').read_text())+json.loads((P/'lots-1-151.json').read_text());by={l['lot']:l for l in lots}
# Approximate drawing-to-viewer tie points: visually identified lot centers in page 3 render at 0.8x.
controls=[(1,350,1059),(125,416,650),(200,1248,374),(61,530,400),(149,886,874)]
A=[];B=[]
for n,x,y in controls:
 A.append([x,y,1]); q=Polygon([T.transform(lon,lat) for lat,lon in by[n]['poly']]).centroid;B.append([q.x,q.y])
M=np.linalg.lstsq(A,B,rcond=None)[0];res=np.linalg.norm(np.array(A)@M-B,axis=1)
def conv(pts,offset=(0,0)):
 return [[round(v,7) for v in Inv.transform(* (np.array([x-offset[0],y-offset[1],1])@M))][::-1] for x,y in pts]
roads=[
 ('Avenida Valdivieso',[(288,452),(340,465),(470,487),(600,510),(765,538),(885,562),(919,578),(933,622),(969,770),(1006,957),(1010,1006),(986,1197)]),
 ('Calle 1',[(498,297),(468,475),(442,604),(402,852),(378,995),(365,1015),(238,994)]),
 ('Calle 2',[(402,862),(236,833),(218,842)]),
 ('Calle 3',[(945,697),(598,640),(457,616),(263,582),(232,581),(217,594),(215,613),(241,702),(254,716),(420,749)]),
 ('Calle 4',[(486,394),(438,386),(422,369),(405,366),(394,376),(399,390)]),
 ('Calle 5',[(614,510),(630,416),(641,400),(659,398),(851,435)]),
 ('Calle 6',[(749,529),(764,421)]),
 ('Calle 7',[(581,638),(554,769),(974,843)]),
 ('Calle 8',[(1287,363),(1119,854),(1105,866),(1089,867),(1040,850),(975,852)]),
 ('Calle 9',[(1144,730),(1042,696)]),
 ('Calle 10',[(1186,600),(1007,540)]),
 ('Calle 11',[(1287,363),(1071,288),(1050,285),(1037,296),(1007,382),(1010,397),(1027,409),(1242,482)]),
 ('Calle 12',[(1173,324),(1210,217),(1218,198),(1212,181),(1199,174),(1186,178),(1181,192),(1184,206)])]
sewers=[
 [(562,1008),(705,1032),(727,900),(750,768),(772,634),(795,497),(810,415),(824,319)],
 [(530,867),(628,883),(727,900)],[(554,597),(663,615),(772,634),(934,661),(1096,688),(1258,715),(1296,860),(1332,996),(1322,1080),(1462,1102)],
 [(750,768),(655,752),(558,736),(533,624),(554,597)],
 [(618,468),(795,497),(929,520),(1073,543),(1219,569),(1258,715)],
 [(718,390),(810,415)],[(929,520),(943,435),(956,410),(1084,431),(1168,445)],[(1073,543),(1084,431)],
 [(934,661),(877,789),(1017,813),(1157,836),(1296,860)],
 [(1531,204),(1488,328),(1356,292),(1319,400),(1372,430),(1468,462),(1567,495),(1610,368),(1488,328)],
 [(1567,495),(1525,622),(1483,749),(1439,876),(1296,860)],[(1525,622),(1424,589),(1325,555)],[(1483,749),(1364,709)]]
features=[{'name':n,'kind':'street','source_page':5,'geometry_source_page':3,'coordinates':conv(ps),'note':'Approximate traced centerline; display ribbon is not pavement or right-of-way width.'} for n,ps in roads]
features += [{'name':f'Sanitary route {i+1}','kind':'sewer','source_page':17,'coordinates':conv(ps,(320,14)),'note':'Surface-projected schematic of the drawn route; no pipe depth, diameter or flow validation.'} for i,ps in enumerate(sewers)]
areas=[('Park',[(460,637),(560,654),(545,749),(446,732)]),('Play area',[(442,750),(541,768),(532,824),(427,805)]),('Retention basin',[(1324,216),(1390,235),(1448,268),(1508,315),(1485,345),(1420,360),(1300,324),(1294,311)])]
features += [{'name':n,'kind':'area','source_page':3,'coordinates':conv(ps)} for n,ps in areas]
data={'registration':{'method':'Approximate affine fit from five visually located page-3 lot centers to existing viewer polygons. Not independent ground control. Source raster coordinates at 0.8x PDF rendering.','controls':[{'lot':c[0],'pixel':list(c[1:]),'residual_m':round(float(r),2)} for c,r in zip(controls,res)],'rms_m':round(float(np.sqrt(np.mean(res**2))),2),'matrix':M.tolist(),'warning':'Residual measures internal fit only; inherited survey/trace uncertainty remains. Sewer sheet matched by approximately 320 px east and 14 px south translation.'},'features':features}
json.dump(data,open('work/plan/infrastructure.json','w'),indent=2)
rows=[]
for L in lots:
 q=Polygon([T.transform(lon,lat) for lat,lon in L['poly']]);L['computed_area_m2']=round(q.area,2);L['area_delta_pct']=round(100*(q.area/L['area_table_m2']-1),1)
 rows.append({'lot':L['lot'],'block':L['block'],'phase':1 if L['lot']>=181 else 2,'plan_m2':L['area_table_m2'],'drawn_m2':L['computed_area_m2'],'difference_pct':L['area_delta_pct']})
with open('outputs/lot-area-audit.csv','w') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
json.dump(lots,open('work/plan/audited-lots.json','w'))
D=fitz.open('/Users/foleyfamily/Documents/Penuelas Plans/PLANO - URBANIZACION PH-1-2.pdf')
titles=['Title & location','Survey','Lotification','Grading','Streets','Street profiles: avenue','Street profiles 1–4','Street profiles 5–10','Street profiles 11–12','Intersections','Drainage catchments','Stormwater','Storm profiles','Storm details','Entrance / PR-132','Highway details','Sanitary sewer','Potable water','Sanitary profiles A','Sanitary profiles B','Sanitary profiles C','Sanitary profiles D','Manhole details','Water details','Electrical notes','Primary electrical','Secondary electrical','Electrical details A','Electrical details B','Electrical easements']
sheets=[]
for i,p in enumerate(D):
 pix=p.get_pixmap(matrix=fitz.Matrix(1,1));src='data:image/jpeg;base64,'+base64.b64encode(pix.tobytes('jpeg',jpg_quality=83)).decode();sheets.append({'page':i+1,'title':titles[i],'src':src})
json.dump(sheets,open('work/plan/sheets.json','w'))
print('Registration',data['registration']);print('Area flags >20%',sum(abs(r['difference_pct'])>20 for r in rows),'of',len(rows));print('sheet data MB',Path('work/plan/sheets.json').stat().st_size/1e6)
