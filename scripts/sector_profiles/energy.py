import sys,re; sys.path.insert(0, __import__("os").path.dirname(__file__))
from common import mk_env, finish
S,src,site,C=mk_env()
src("wei","https://www.iea.org/reports/world-energy-investment-2026/regional-dashboards","IEA","2026-06","World Energy Investment 2026")
src("wei_news","https://iea.org/news/impacts-of-middle-east-conflict-set-to-reshape-energy-investment-plans-as-disruptions-put-focus-on-security","IEA","2026-06","Impacts of Middle East conflict set to reshape energy investment plans")
src("wei_ren","https://mercomindia.com/global-energy-investment-hits-3-4-trillion-as-security-concerns-reshape-spending","Mercom (IEA WEI 2026)","2026-06","Global energy investment hits $3.4 trillion")
src("eai","https://iea.org/topics/artificial-intelligence","IEA","2026","Energy and AI")
src("eai_nov","https://www.spglobal.com/energy/en/news-research/latest-news/electric-power/111926-ai-boom-set-to-double-data-center-power-demand-by-2030-iea","S&P Global (IEA)","2026-11-19","AI boom set to double data center power demand by 2030")
G={"og":"Oil and gas majors","util":"Utilities","ipp":"Power producers selling to data centres","nuc":"Nuclear and fuel","fus":"Fusion","ren":"Solar and wind","grid":"Gas turbines and grid equipment","bat":"Batteries and storage","geo":"Geothermal and other clean firm power"}
L={"og":"Fuels","util":"Generation","ipp":"Generation","nuc":"Storage and new nuclear","fus":"Storage and new nuclear","ren":"Generation","grid":"Grid equipment","bat":"Storage and new nuclear","geo":"Generation"}
rows="""exxonmobil|ExxonMobil|og|XOM|US|https://corporate.exxonmobil.com|ExxonMobil is the largest Western oil and gas producer, with big positions in Guyana and the Permian Basin.|Grow low-cost oil and gas output and chemicals.|Oil, gas, chemicals|Scale and low costs|Exposure to oil prices|LNG and carbon capture|Energy transition
chevron|Chevron|og|CVX|US|https://www.chevron.com|Chevron is a US oil major that bought Hess, adding a stake in Guyana.|Grow cash flow from oil and gas.|Oil and gas|Strong balance sheet|Oil price exposure|Guyana|Transition
shell|Shell|og|SHEL|UK|https://www.shell.com|Shell is a UK oil major and the world's largest LNG trader.|Focus on LNG and cash returns.|LNG, oil|LNG leadership|Past strategy shifts|Asian gas demand|Price swings
bp|BP|og|BP|UK|https://www.bp.com|BP has refocused on oil and gas after scaling back its clean-energy plans.|Restore returns through oil and gas.|Oil and gas|Assets and trading|Debt and strategy changes|Upstream growth|Activist pressure
totalenergies|TotalEnergies|og|TTE|France|https://totalenergies.com|TotalEnergies combines oil, LNG and a growing power business.|Be a multi-energy company.|Oil, LNG, power|Balanced mix|Lower power returns|Integrated power|Price swings
saudi-aramco|Saudi Aramco|og||Saudi Arabia|https://www.aramco.com|Aramco is the world's largest oil producer.|Supply oil at the lowest cost.|Crude oil|Lowest costs and reserves|State control|Gas growth|Regional conflict
nextera-energy|NextEra Energy|util|NEE|US|https://www.nexteraenergy.com|NextEra owns Florida Power & Light and the largest US renewables developer.|Build renewables and storage at scale.|Utility, renewables|Scale in renewables|Rate sensitivity|Data-centre demand|Policy changes
duke-energy|Duke Energy|util|DUK|US|https://www.duke-energy.com|Duke Energy is a large regulated utility in the Carolinas and Florida.|Grow its regulated asset base.|Regulated power|Steady returns|Regulation|Load growth|Storm costs
southern-company|Southern Company|util|SO|US|https://www.southerncompany.com|Southern Company runs utilities in the US South and Vogtle nuclear plant.|Meet data-centre load in the South.|Regulated power|Nuclear fleet|Past cost overruns|Load growth|Regulation
dominion-energy|Dominion Energy|util|D|US|https://www.dominionenergy.com|Dominion serves Virginia, the world's largest data-centre market.|Connect data centres in Virginia.|Regulated power|Data-centre location|Capex needs|Offshore wind|Cost recovery
iberdrola|Iberdrola|util||Spain|https://www.iberdrola.com|Iberdrola is a global utility focused on networks and renewables.|Grow networks in the UK and US.|Networks, renewables|Network scale|Debt|Grid investment|Regulation
enel|Enel|util||Italy|https://www.enel.com|Enel is Italy's largest utility with networks in Europe and Latin America.|Grow regulated networks.|Networks, generation|Scale|Debt|Grid spending|Regulation
constellation-energy|Constellation Energy|ipp|CEG|US|https://www.constellationenergy.com|Constellation runs the largest US nuclear fleet and signs power deals with tech firms; it agreed to buy Calpine.|Sell clean, firm power to data centres.|Nuclear and gas power|Nuclear fleet|Regulatory limits on co-location|Tech contracts|Power-price swings
vistra|Vistra|ipp|VST|US|https://vistracorp.com|Vistra owns gas, nuclear and coal plants, mainly in Texas.|Sell power to data centres.|Power generation|Texas position|Fossil exposure|Data-centre deals|Price swings
talen-energy|Talen Energy|ipp|TLN|US|https://www.talenenergy.com|Talen owns the Susquehanna nuclear plant and supplies Amazon.|Sell firm power to hyperscalers.|Nuclear and gas|Amazon contract|Concentration|More deals|Regulation
nrg-energy|NRG Energy|ipp|NRG|US|https://www.nrg.com|NRG sells power and home services, mainly in Texas.|Grow generation for new demand.|Power and retail|Retail base|Fuel costs|Load growth|Competition
cameco|Cameco|nuc|CCJ|Canada|https://www.cameco.com|Cameco mines and processes uranium and co-owns Westinghouse.|Supply fuel for new nuclear.|Uranium|Top-tier mines|Price cycles|Reactor build-out|Supply shocks
centrus-energy|Centrus Energy|nuc|LEU|US|https://www.centrusenergy.com|Centrus enriches uranium, including HALEU for advanced reactors.|Build US enrichment.|Enrichment|US enrichment role|Small scale|HALEU demand|Government dependence
westinghouse|Westinghouse|nuc||US|https://www.westinghousenuclear.com|Westinghouse designs the AP1000 reactor and supplies nuclear fuel and services.|Build new large reactors.|AP1000|Proven design|Past cost overruns|New builds|Delivery risk
oklo|Oklo|nuc|OKLO|US|https://www.oklo.com|Oklo is developing small fast reactors to sell power directly.|Sell power from small reactors.|Aurora powerhouse|Customer interest|No revenue yet|Data-centre demand|Licensing
nuscale|NuScale Power|nuc|SMR|US|https://www.nuscalepower.com|NuScale has the first US-approved small modular reactor design.|Deploy small reactors.|NuScale SMR|Licensed design|Few orders|TVA programme|Cost
kairos-power|Kairos Power|nuc||US|https://kairospower.com|Kairos is developing salt-cooled reactors, with a Google power deal.|Build advanced reactors.|Hermes reactor|Google deal|Early stage|Fleet deals|Licensing
terrapower|TerraPower|nuc||US|https://www.terrapower.com|TerraPower, backed by Bill Gates, is building the Natrium reactor in Wyoming.|Commercialise Natrium.|Natrium|Funding|Fuel supply|Deployment|Delays
x-energy|X-energy|nuc|XE|US|https://x-energy.com|X-energy develops gas-cooled small reactors, with Amazon and Dow as partners.|Deploy Xe-100 reactors.|Xe-100|Amazon partnership|Early|Fleet orders|Licensing
commonwealth-fusion|Commonwealth Fusion Systems|fus||US|https://cfs.energy|CFS is building the SPARC fusion machine and has a Google power agreement.|Show net fusion energy.|SPARC, ARC|Funding and magnets|Unproven|Power deals|Technical risk
helion|Helion|fus||US|https://www.helionenergy.com|Helion is building a fusion plant to supply Microsoft.|Deliver fusion power to Microsoft.|Polaris|Microsoft deal|Unproven|First power|Technical risk
tae-technologies|TAE Technologies|fus||US|https://tae.com|TAE is developing fusion, backed by private investors.|Commercialise fusion.|Fusion research|Long record|Unproven|Funding|Technical risk
tokamak-energy|Tokamak Energy|fus||UK|https://tokamakenergy.com|Tokamak Energy develops spherical tokamaks and magnets.|Build compact fusion.|Tokamaks, magnets|Magnet tech|Early|Magnet sales|Technical risk
first-solar|First Solar|ren|FSLR|US|https://www.firstsolar.com|First Solar makes thin-film solar panels in the US.|Lead US-made solar.|Solar modules|US factories|Policy reliance|Tariff protection|Chinese prices
longi|LONGi|ren||China|https://www.longi.com|LONGi is one of the largest solar panel makers.|Lead silicon solar.|Solar modules|Scale|Losses from price war|Efficiency gains|Overcapacity
vestas|Vestas|ren||Denmark|https://www.vestas.com|Vestas is the largest wind turbine maker outside China.|Lead wind turbines.|Wind turbines|Installed base|Thin margins|Onshore demand|Chinese rivals
orsted|Ørsted|ren||Denmark|https://orsted.com|Ørsted is the largest offshore wind developer.|Build offshore wind.|Offshore wind|Experience|US setbacks|European auctions|Policy risk
enphase|Enphase|ren|ENPH|US|https://enphase.com|Enphase makes microinverters for home solar.|Lead home energy systems.|Microinverters|Brand|Weak residential demand|Batteries|Competition
ge-vernova|GE Vernova|grid|GEV|US|https://www.gevernova.com|GE Vernova makes gas turbines, grid equipment and wind turbines, with a large turbine backlog.|Power and connect new demand.|Gas turbines, grid|Turbine backlog|Wind losses|Data-centre power|Supply limits
siemens-energy|Siemens Energy|grid||Germany|https://www.siemens-energy.com|Siemens Energy makes gas turbines and grid equipment.|Supply turbines and grids.|Gas turbines, grid|Backlog|Wind unit problems|Grid demand|Execution
mitsubishi-heavy|Mitsubishi Heavy Industries|grid||Japan|https://www.mhi.com|Mitsubishi Heavy is a leading gas turbine maker.|Supply large gas turbines.|Gas turbines|Share|Capacity|Demand|Competition
hitachi-energy|Hitachi Energy|grid||Switzerland|https://www.hitachienergy.com|Hitachi Energy is the largest maker of transformers and HVDC.|Supply grid equipment.|Transformers, HVDC|Leadership|Capacity|Grid build-out|Lead times
eaton|Eaton|grid|ETN|US / Ireland|https://www.eaton.com|Eaton sells electrical equipment for data centres and utilities.|Power data centres and grids.|Electrical systems|Demand|Capacity|Data centres|Cycles
quanta-services|Quanta Services|grid|PWR|US|https://www.quantaservices.com|Quanta builds power lines and grid infrastructure.|Build the grid.|Grid construction|Scale|Labour limits|Grid spending|Project risk
schneider-electric|Schneider Electric|grid||France|https://www.se.com|Schneider Electric sells electrical and automation equipment.|Electrify buildings and data centres.|Electrical equipment|Breadth|Cycles|Data centres|Competition
catl|CATL|bat||China|https://www.catl.com|CATL is the world's largest battery maker for cars and storage.|Lead batteries worldwide.|Batteries|Scale and cost|US restrictions|Grid storage|Trade barriers
byd|BYD|bat||China|https://www.byd.com|BYD makes electric cars and batteries.|Lead EVs and batteries.|EVs, batteries|Vertical integration|Price war|Exports|Tariffs
lg-energy-solution|LG Energy Solution|bat||South Korea|https://www.lgensol.com|LG Energy Solution makes batteries, with US factories.|Grow US storage batteries.|Batteries|US plants|EV slowdown|Storage demand|Chinese rivals
tesla|Tesla Energy|bat|TSLA|US|https://www.tesla.com/energy|Tesla's energy business sells Megapack and Powerwall batteries.|Scale grid storage.|Megapack|Scale|Part of a car maker|Data-centre storage|Competition
fluence|Fluence|bat|FLNC|US|https://fluenceenergy.com|Fluence builds grid battery systems, backed by Siemens and AES.|Lead grid storage.|Battery systems|Projects|Thin margins|Storage growth|Supply chain
form-energy|Form Energy|bat||US|https://formenergy.com|Form Energy makes iron-air batteries for multi-day storage.|Enable long-duration storage.|Iron-air batteries|Low cost|Early|Utility pilots|Execution
fervo-energy|Fervo Energy|geo|FRVO|US|https://fervoenergy.com|Fervo drills enhanced geothermal wells, building the Cape Station project in Utah.|Make geothermal widely available.|Enhanced geothermal|Drilling advances|Early|Tech contracts|Cost
ormat|Ormat Technologies|geo|ORA|US|https://www.ormat.com|Ormat builds and runs geothermal power plants.|Grow geothermal power.|Geothermal plants|Experience|Small|Data-centre deals|Resource risk
quaise-energy|Quaise Energy|geo||US|https://www.quaise.energy|Quaise is developing deep drilling with millimetre waves.|Reach super-deep geothermal.|Millimetre-wave drilling|Novel|Unproven|Deep geothermal|Technical risk
bloom-energy|Bloom Energy|geo|BE|US|https://www.bloomenergy.com|Bloom makes fuel cells for on-site power, including for data centres.|Power data centres on-site.|Fuel cells|Speed to power|Gas dependence|AI demand|Cost"""
cs=[]
extra={"constellation-energy":["eai_nov"],"vistra":["eai_nov"],"talen-energy":["eai_nov"],"dominion-energy":["eai"]}
for line in rows.strip().split("\n"):
    slug,name,g,t,hq,url,summ,aim,prod,s,w,o,th=line.split("|")
    sid=site(slug,url,name)
    c=C(slug,name,G[g],hq or "Global",[L[g]],summ,aim,[(prod,"Live",name)],([s],[w],[o],[th]),[sid]+extra.get(slug,[]),ticker=t or None,aliases=[name])
    c["products"]=[{"name":prod,"status":"Live","what":aim}]
    cs.append(c)
market={"intro":"Energy investment is led by electricity: grids, renewables, storage and nuclear now take most of the money, while AI data centres are adding new demand.",
 "figures":[{"label":"Global energy investment, 2026","value":"$3.4tn","note":"+5% on 2025 (IEA estimate)","url":S["wei"]["url"],"publisher":"IEA"},
  {"label":"Clean energy and grids","value":"$2.2tn","note":"vs about $1.2tn for oil, gas and coal","url":S["wei_news"]["url"],"publisher":"IEA"},
  {"label":"Renewable power investment","value":"~$665bn","note":"Solar $365bn, wind $200bn","url":S["wei_ren"]["url"],"publisher":"Mercom (IEA)"},
  {"label":"Data-centre electricity, 2025","value":"485 TWh","note":"1.5% of world demand; +17% in 2025","url":S["eai"]["url"],"publisher":"IEA"}],
 "outlook":[{"text":"The IEA's base case sees data-centre electricity use roughly doubling to about 950 TWh by 2030, around 3% of global demand.","url":S["eai"]["url"],"publisher":"IEA"},
  {"text":"The IEA expects a further $4 trillion of data-centre-related spending by 2030.","url":S["eai_nov"]["url"],"publisher":"S&P Global"}]}
finish(S,cs,market,"/home/claude/crypto-research/website/lib/sectorProfiles/energy.json")
