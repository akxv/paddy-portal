import requests,time,json
U={'User-Agent':'paddy-portal/1.0 (+https://github.com/akxv/paddy-portal)'}
def g(n,u,**k):
    t=time.time()
    try:
        r=(requests.post if 'json' in k else requests.get)(u,headers=U,timeout=60,**k); b=r.text
        print('##',n,r.status_code,len(r.content),round(time.time()-t,1),'s |',b[:k.pop('n',500) if False else 500].replace('\n',' '))
    except Exception as e: print('##',n,'FAIL',repr(e)[:200])
A='https://api.agmarknet.gov.in/v1/'
g('agm state',A+'price-trend/wholesale-prices-monthly?report_mode=Statewise&commodity=2&year=2026&month=12')
g('agm var',A+'price-trend/varietywise-prices-monthly?report_mode=Districtwise&commodity=2&year=2026&month=12&state=20')
g('agm market',A+'price-trend/wholesale-prices-monthly?report_mode=Marketwise&commodity=2&year=2026&month=12&state=20&district=350')
g('agm sf',A+'price-trend/state-filter?commodity=2')
g('agm df',A+'price-trend/district-filter?commodity=2&state=20')
g('agm yf',A+'price-trend/year-filter?commodity=2')
g('agm old',A+'price-trend/wholesale-prices-monthly?report_mode=Districtwise&commodity=2&year=2015&month=10&state=20')
g('agm arr',A+'price-trend/wholesale-arrivals-monthly?report_mode=Districtwise&commodity=2&year=2026&month=12&state=20')
C='https://agmarknet.ceda.ashoka.edu.in/api/'
g('ceda',C+'prices',json={'state_id':27,'commodity_id':2,'district_id':509,'calculation_type':'m','start_date':'2005-01-01','end_date':'2026-12-31'})
g('ceda st',C+'prices',json={'state_id':27,'commodity_id':2,'district_id':0,'calculation_type':'m','start_date':'2000-01-01','end_date':'2026-12-31'})
g('ckan','https://ckandev.indiadataportal.com/api/3/action/datastore_search?resource_id=078fd1ea-dab6-4aca-aed9-3a4b8b2c761d&limit=1')
g('nasa','https://power.larc.nasa.gov/api/temporal/daily/point?parameters=PRECTOTCORR&community=AG&longitude=79.65&latitude=20.1&start=20261220&end=20261229&format=JSON')
g('oni','https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt')
g('wk','https://www.cpc.ncep.noaa.gov/data/indices/wksst9120.for')
g('ensoprob','https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso/roni/probabilities.php')
g('iri','https://iri.columbia.edu/~forecast/ensofcst/Data/enso_plumes.json')
g('wb','https://www.worldbank.org/en/research/commodity-markets')
g('gnews','https://news.google.com/rss/search?q=paddy+OR+rice+price+India+when:7d&hl=en-IN&gl=IN&ceid=IN:en')
g('pib','https://www.pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3')
g('om','https://api.open-meteo.com/v1/forecast?latitude=20.1&longitude=79.65&daily=precipitation_sum,temperature_2m_max&forecast_days=16&timezone=Asia/Kolkata')
g('omseas','https://seasonal-api.open-meteo.com/v1/seasonal?latitude=20.1&longitude=79.65&daily=precipitation_sum&forecast_days=183')
g('omarch','https://archive-api.open-meteo.com/v1/archive?latitude=20.1&longitude=79.65&start_date=2026-12-01&end_date=2026-12-20&daily=precipitation_sum&timezone=Asia/Kolkata')
g('fx','https://api.frankfurter.dev/v1/latest?base=USD&symbols=INR')
g('njtek','https://raw.githubusercontent.com/njtek/india-open-data/data/mandi/status.json')
g('imd','https://mausam.imd.gov.in/mumbai/mcdata/Seasonal.pdf')
g('datagov','https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070?format=json&limit=1')
