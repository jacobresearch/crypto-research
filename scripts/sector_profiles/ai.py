import sys,re; sys.path.insert(0, __import__("os").path.dirname(__file__))
from common import mk_env, finish
S,src,site,C=mk_env()
src("gartner","https://www.gartner.com/en/newsroom/press-releases/2026-11-12-gartner-forecasts-artificial-intelligence-infrastructure-spending-to-represent-59-percent-of-total-global-artificial-intelligence-spending-in-2027","Gartner","2026-11-12","AI infrastructure spending to be 59% of total AI spending in 2027")
src("gartner_sep","https://www.gartner.com/en/newsroom/press-releases/2026-09-16-gartner-forecasts-worldwide-ai-spending-to-grow-49-point-5-percent-in-2026","Gartner","2026-09-16","Worldwide AI spending to grow 49.5% in 2026")
src("capex","https://www.mobileworldlive.com/ai-cloud/ai-spending-spree-closes-in-on-1-trillion/","Mobile World Live (MTN Consulting)","2026-11","AI spending spree closes in on $1 trillion")
src("moodys","https://datacenterdynamics.com/en/news/moodys-hyperscaler-capex-forecasts-marked-up-by-85bn-to-close-in-on-1trn-by-2027/","DatacenterDynamics (Moody's)","2026","Hyperscaler capex forecasts close in on $1tn by 2027")
src("q3capex","https://www.fool.com/research/ai-companies-spending-on-data-centers/","Motley Fool","2026-11","How much AI companies spend on data centres")
src("labs","https://fourweekmba.com/ai-openai-vs-anthropic-run-rates-in-2026-50b-vs-81b-charted/","FourWeekMBA","2026-12","OpenAI vs Anthropic run-rates in 2026")
src("labs_acct","https://news.bgov.com/securities-law/black-box-revenue-from-anthropic-and-openai-stumps-traders","Bloomberg Government","2026-10-09","Black-box revenue from Anthropic and OpenAI")
src("genai_rev","https://epoch.ai/gradient-updates/an-update-on-ais-most-important-number","Epoch AI","2026-08-27","An update on AI's most important number")
src("msft_ai","https://statista.com/chart/35046/capital-expenditure-of-meta-alphabet-amazon-and-microsoft/","Statista","2026-05","Capital expenditure of Meta, Alphabet, Amazon and Microsoft")
src("iren","https://www.sec.gov/Archives/edgar/data/0001878848/000187884826000065/irenreportsq1-fy27result.htm","IREN (SEC 8-K)","2026-11-05","IREN Reports Q1 FY27 Results")
src("wulf","https://blockspace.media/insight/terawulf-third-quarter-earnings-2026/","Blockspace","2026-11-06","TeraWulf books $63M in Q3 HPC lease revenue")
src("hut","https://www.coindesk.com/markets/2026/03/27/bitcoin-miners-are-becoming-ai-companies-and-selling-their-btc-to-fund-the-transition","CoinDesk","2026-03-27","Bitcoin miners are becoming AI companies")
G={"labs":"Frontier model labs","open":"Open-weight and specialist models","chips":"AI chips","fab":"Foundries, memory and equipment","cloud":"Hyperscale clouds","gpu":"GPU clouds","dc":"Data centres, power and cooling","net":"Networking","data":"Data and developer tools","apps":"AI applications and agents","dec":"Decentralised compute"}
L={"labs":"Foundation models","open":"Foundation models","chips":"Semiconductors","fab":"Semiconductors","cloud":"Cloud and compute","gpu":"Cloud and compute","dc":"Physical infrastructure","net":"Physical infrastructure","data":"Data and tooling","apps":"Applications","dec":"Cloud and compute"}
# slug|name|group|ticker|hq|site|summary|aim|product|s|w|o|t
rows="""openai|OpenAI|labs||US|https://openai.com|OpenAI makes ChatGPT and the GPT models; it said its annualised revenue ended November 2026 at about $50bn, counting only its net share of cloud-partner sales.|Build general AI and the leading consumer AI product.|ChatGPT and API|Largest consumer AI product|Heavy compute costs and losses|Enterprise and devices|Anthropic and Google in enterprise
anthropic|Anthropic|labs|ANT|US|https://www.anthropic.com|Anthropic makes the Claude models and leads enterprise and coding use; its reported run-rate revenue was about $81bn at 31 October 2026, counting gross cloud-partner sales.|Build safe frontier AI for businesses.|Claude and Claude Code|Enterprise and coding leadership|Large compute commitments|Agents and enterprise adoption|Competition from OpenAI and Google
google-deepmind|Google DeepMind|labs|GOOGL|UK / US|https://deepmind.google|Google DeepMind builds Alphabet's Gemini models, trained on Google's own TPU chips.|Keep Google at the frontier of AI.|Gemini|Own chips and distribution|Cannibalisation of search|AI across Google products|Rival labs
meta|Meta|labs|META|US|https://ai.meta.com|Meta builds the Llama models and AI across its apps, with 2026 capex guided to $135bn to $145bn.|Put AI into its apps and ads.|Llama and Meta AI|Billions of users|Very high capex|AI-driven ads|Returns on spending
xai|xAI (SpaceX)|labs||US|https://x.ai|xAI, now part of SpaceX, makes the Grok models and runs large GPU clusters.|Compete at the frontier with Grok.|Grok|Huge compute build-out|Smaller enterprise base|Integration with X and SpaceX|Cost of scale
mistral-ai|Mistral AI|labs||France|https://mistral.ai|Mistral is Europe's leading model maker, offering open and commercial models.|Be Europe's AI champion.|Mistral models|European sovereignty demand|Smaller scale|European governments and firms|US labs
deepseek|DeepSeek|labs||China|https://www.deepseek.com|DeepSeek is a Chinese lab known for efficient open-weight models.|Lead efficient open models.|DeepSeek models|Low training cost|Export-control limits on chips|Chinese adoption|Chip access
moonshot-ai|Moonshot AI|labs||China|https://www.moonshot.cn|Moonshot AI makes the Kimi models in China.|Compete in Chinese AI.|Kimi|Strong models|Domestic focus|Agents|Chip limits
alibaba-qwen|Alibaba Qwen|labs||China|https://qwenlm.github.io|Qwen is Alibaba's family of open-weight models, widely used by developers.|Lead open models for Alibaba Cloud.|Qwen|Wide open-source use|Monetisation|Cloud demand|Chip limits
cohere|Cohere|open||Canada|https://cohere.com|Cohere sells models and tools for enterprise search and agents.|Serve private enterprise AI.|Command models|Enterprise focus|Smaller than frontier labs|Regulated sectors|Bigger labs
ai21-labs|AI21 Labs|open||Israel|https://www.ai21.com|AI21 Labs builds language models for enterprises.|Serve enterprise language tasks.|Jamba|Efficient models|Small|Enterprise niches|Larger labs
reka|Reka|open||US|https://www.reka.ai|Reka builds multimodal models.|Offer multimodal AI.|Reka models|Multimodal focus|Small|Partnerships|Larger labs
black-forest-labs|Black Forest Labs|open||Germany|https://bfl.ai|Black Forest Labs makes the FLUX image models.|Lead image generation.|FLUX|Quality|Narrow|Licensing|Big labs
stability-ai|Stability AI|open||UK|https://stability.ai|Stability AI makes Stable Diffusion image models.|Sell image and media models.|Stable Diffusion|Brand|Past financial strain|Enterprise licensing|Competition
midjourney|Midjourney|open||US|https://www.midjourney.com|Midjourney is a subscription image-generation service.|Lead creative image generation.|Midjourney|Profitable niche|Narrow product|Video|Big labs
elevenlabs|ElevenLabs|open||US / UK|https://elevenlabs.io|ElevenLabs makes voice generation and voice agents.|Lead AI voice.|Voice models and agents|Quality leader|Competition|Voice agents|Big labs
nvidia|NVIDIA|chips|NVDA|US|https://www.nvidia.com|NVIDIA sells most AI accelerators, networking and software (CUDA); see its full business analysis.|Remain the platform for AI computing.|GPUs, NVLink, CUDA|Full-stack leader|Revenue concentrated in a few hyperscalers|Inference and physical AI|Custom chips
amd|AMD|chips|AMD|US|https://www.amd.com|AMD sells Instinct GPUs, the main merchant alternative to NVIDIA, and EPYC CPUs.|Win share in AI data centres.|Instinct GPUs|Credible alternative|Software gap|Large AI contracts|NVIDIA
broadcom|Broadcom|chips|AVGO|US|https://www.broadcom.com|Broadcom designs custom AI chips for hyperscalers and sells data-centre networking.|Lead custom AI silicon.|Custom accelerators, Ethernet switches|Hyperscaler relationships|Customer concentration|More custom-chip customers|Customers designing in-house
marvell|Marvell|chips|MRVL|US|https://www.marvell.com|Marvell makes custom chips and optical connectivity for data centres and agreed to buy Lumentum.|Grow in custom silicon and optics.|Custom chips, electro-optics|Optics|Lost custom wins|Lumentum deal|Broadcom
intel|Intel|chips|INTC|US|https://www.intel.com|Intel makes CPUs and is rebuilding its foundry business.|Recover in data centres and manufacturing.|Xeon, foundry|Scale and US fabs|Lost share|Foundry customers|TSMC and AMD
cerebras|Cerebras|chips|CBRS|US|https://www.cerebras.ai|Cerebras builds wafer-scale AI chips and sells fast inference.|Lead fast inference.|Wafer-scale engine|Speed|Customer concentration|Inference demand|NVIDIA
groq|Groq|chips||US|https://groq.com|Groq makes inference chips (LPUs).|Serve low-latency inference.|LPU|Speed|Scale|Inference|Bigger rivals
tenstorrent|Tenstorrent|chips||Canada / US|https://tenstorrent.com|Tenstorrent designs AI chips and RISC-V CPUs.|Offer open alternatives.|AI processors|Open approach|Small|Licensing|Incumbents
tsmc|TSMC|fab|TSM|Taiwan|https://www.tsmc.com|TSMC manufactures almost all leading AI chips and the advanced packaging they need.|Stay the foundry for AI.|Advanced nodes, CoWoS|Technology lead|Taiwan risk|Packaging capacity|Geopolitics
sk-hynix|SK Hynix|fab||South Korea|https://www.skhynix.com|SK Hynix is the leading supplier of high-bandwidth memory for AI chips.|Keep HBM leadership.|HBM|HBM share|Memory cycles|HBM4|Samsung and Micron
samsung-electronics|Samsung Electronics|fab||South Korea|https://www.samsung.com|Samsung makes memory, including HBM, and runs a foundry.|Regain AI memory share.|HBM, foundry|Scale|Late on HBM|HBM4|SK Hynix
micron|Micron|fab|MU|US|https://www.micron.com|Micron makes DRAM, HBM and flash memory.|Grow in AI memory.|HBM, DRAM|US maker|Cyclical|AI memory demand|Korean rivals
asml|ASML|fab|ASML|Netherlands|https://www.asml.com|ASML makes the EUV lithography machines needed for leading-edge chips.|Supply every leading fab.|EUV systems|Monopoly in EUV|China limits|High-NA EUV|Export controls
applied-materials|Applied Materials|fab|AMAT|US|https://www.appliedmaterials.com|Applied Materials sells chip-making equipment.|Supply AI-driven fab build-outs.|Deposition and etch tools|Breadth|China exposure|Advanced packaging|Cycles
lam-research|Lam Research|fab|LRCX|US|https://www.lamresearch.com|Lam Research sells etch and deposition tools, key for memory.|Grow with memory and logic.|Etch tools|Memory exposure|Cycles|HBM build-out|China limits
sandisk|SanDisk|fab|SNDK|US|https://www.sandisk.com|SanDisk makes flash storage, in demand for AI data centres.|Supply AI storage.|NAND flash, SSDs|Demand for storage|Cyclical|AI inference data|Competition
microsoft|Microsoft|cloud|MSFT|US|https://www.microsoft.com|Microsoft runs Azure and Copilot; its AI business was at a $37bn annual run rate in early 2026, and calendar 2026 capex was guided to about $170bn.|Lead enterprise AI through Azure and Copilot.|Azure, Copilot|Enterprise distribution|Capacity constraints|Copilot adoption|Returns on capex
amazon|Amazon|cloud|AMZN|US|https://aws.amazon.com|Amazon runs AWS, the largest cloud, and its own Trainium chips; 2026 capex was about $220bn.|Keep AWS the default cloud for AI.|AWS, Trainium, Bedrock|Largest cloud|Negative free cash flow in 2026|Trainium and Anthropic|Azure and Google
alphabet|Alphabet|cloud|GOOGL|US|https://cloud.google.com|Alphabet runs Google Cloud and TPUs; its cloud backlog nearly doubled to over $460bn in early 2026 and capex was guided to $195bn to $205bn.|Win AI with its own chips and models.|Google Cloud, TPUs, Gemini|Own chips and models|Search disruption|TPU sales to others|Rivals
oracle|Oracle|cloud|ORCL|US|https://www.oracle.com/cloud|Oracle has become a major AI cloud provider through large contracts, spending heavily ahead of revenue.|Become a top AI cloud.|OCI|Large contracted backlog|Deeply negative free cash flow|Backlog conversion|Customer concentration
alibaba-cloud|Alibaba Cloud|cloud||China|https://www.alibabacloud.com|Alibaba Cloud is China's largest cloud provider.|Lead AI cloud in China.|Alibaba Cloud|Domestic leadership|Chip limits|Chinese AI demand|Regulation
coreweave|CoreWeave|gpu|CRWV|US|https://www.coreweave.com|CoreWeave is the largest GPU cloud, renting NVIDIA capacity to labs and hyperscalers, largely funded with debt.|Be the AI hyperscaler.|GPU cloud|Scale and NVIDIA ties|Debt and customer concentration|Long contracts|GPU price falls
nebius|Nebius|gpu|NBIS|Netherlands|https://nebius.com|Nebius is a GPU cloud spun out of Yandex with large Microsoft contracts.|Build a global AI cloud.|GPU cloud|Contracts|Capex needs|Europe and US demand|Competition
iren|IREN|gpu|IREN|Australia / US|https://iren.com|IREN rents NVIDIA GPUs from its own data centres; AI Cloud revenue reached $200m in its September 2026 quarter.|Become an AI cloud provider.|AI Cloud|Owns power and sites|Debt|$20bn backlog|Delivery delays
lambda|Lambda|gpu||US|https://lambda.ai|Lambda rents GPU cloud capacity to developers and labs.|Serve AI developers.|GPU cloud|Developer base|Capital needs|Growth|Competition
crusoe|Crusoe|gpu||US|https://www.crusoe.ai|Crusoe builds energy-first AI data centres, including OpenAI's Abilene campus.|Build AI campuses fast.|AI data centres|Energy access|Capital needs|Large campuses|Execution
together-ai|Together AI|gpu||US|https://www.together.ai|Together AI offers GPU cloud and open-model inference.|Serve open-model builders.|Inference cloud|Open-model focus|Scale|Open models|Bigger clouds
vultr|Vultr|gpu||US|https://www.vultr.com|Vultr is an independent cloud with GPU capacity.|Offer simple GPU cloud.|Cloud GPUs|Price|Scale|Demand|Competition
equinix|Equinix|dc|EQIX|US|https://www.equinix.com|Equinix runs interconnected data centres worldwide.|Host AI inference near users.|Colocation|Network density|Lower-density sites|AI inference|Hyperscaler self-build
digital-realty|Digital Realty|dc|DLR|US|https://www.digitalrealty.com|Digital Realty leases data-centre capacity to clouds and enterprises.|Supply AI-ready capacity.|Data centres|Scale|Power limits|AI leasing|Competition
vertiv|Vertiv|dc|VRT|US|https://www.vertiv.com|Vertiv sells power and liquid cooling for data centres.|Cool dense AI racks.|Cooling and power|AI demand|Capacity|Liquid cooling|Competitors
schneider-electric|Schneider Electric|dc||France|https://www.se.com|Schneider Electric sells electrical and cooling equipment for data centres.|Power AI data centres.|Power distribution|Breadth|Cycles|AI build-out|Competition
eaton|Eaton|dc|ETN|US / Ireland|https://www.eaton.com|Eaton sells electrical equipment for data centres and grids.|Supply power gear.|Electrical systems|Demand|Capacity|Grid and data centres|Cycles
applied-digital|Applied Digital|dc|APLD|US|https://www.applieddigital.com|Applied Digital builds and leases AI data centres.|Lease AI campuses.|HPC campuses|Contracts|Debt|More tenants|Concentration
terawulf|TeraWulf|dc|WULF|US|https://www.terawulf.com|TeraWulf leases AI data centres to Fluidstack and Anthropic; HPC leases were 83% of Q3 2026 revenue.|Develop AI campuses.|HPC leases|Google-backed leases|Debt|Anthropic lease|Delays
hut-8|Hut 8|dc|HUT|US|https://hut8.com|Hut 8 is building AI campuses, including a $7bn, 15-year lease at River Bend.|Build power-first AI campuses.|AI infrastructure|Long lease|Execution|Power|Bitcoin exposure
arista|Arista Networks|net|ANET|US|https://www.arista.com|Arista sells Ethernet switches for AI clusters.|Win AI networking.|Switches|Cloud customers|Concentration|Ethernet for AI|NVIDIA networking
cisco|Cisco|net|CSCO|US|https://www.cisco.com|Cisco sells networking and security, with growing AI infrastructure orders.|Capture enterprise AI networking.|Networking|Installed base|Slower growth|AI orders|Arista
celestica|Celestica|net|CLS|Canada|https://www.celestica.com|Celestica builds networking and server hardware for hyperscalers.|Manufacture AI hardware.|Switches and servers|Hyperscaler ties|Thin margins|Custom hardware|Concentration
coherent|Coherent|net|COHR|US|https://www.coherent.com|Coherent makes optical transceivers for data centres.|Supply AI optics.|Transceivers|Technology|Competition|800G/1.6T|Price pressure
credo|Credo|net|CRDO|US|https://credosemi.com|Credo makes connectivity chips and active electrical cables.|Connect AI racks.|Cables and chips|Growth|Concentration|Rack scale|Competition
lumentum|Lumentum (agreed sale to Marvell)|net|LITE|US|https://www.lumentum.com|Lumentum makes optical components and agreed to be bought by Marvell.|Supply AI optics.|Lasers and optics|Technology|Deal pending|Optical demand|Integration
databricks|Databricks|data||US|https://www.databricks.com|Databricks is a data and AI platform for enterprises.|Be the enterprise data and AI platform.|Lakehouse|Growth|Competition|AI agents|Snowflake
snowflake|Snowflake|data|SNOW|US|https://www.snowflake.com|Snowflake is a cloud data platform adding AI features.|Bring AI to enterprise data.|Data cloud|Customers|Competition|AI workloads|Databricks
scale-ai|Scale AI|data||US|https://scale.com|Scale AI provides training data and evaluation for AI labs; Meta took a large stake in 2025.|Supply data for AI.|Data labelling|Lab relationships|Customer loss after Meta deal|Government|Competition
hugging-face|Hugging Face|data||US / France|https://huggingface.co|Hugging Face hosts open models and datasets.|Be the home of open AI.|Model hub|Community|Monetisation|Enterprise|Cloud providers
pinecone|Pinecone|data||US|https://www.pinecone.io|Pinecone sells a vector database for AI search.|Power retrieval for AI apps.|Vector database|Focus|Databases adding vectors|Agents|Competition
langchain|LangChain|data||US|https://www.langchain.com|LangChain builds frameworks and tools for AI agents.|Be the agent toolkit.|LangChain, LangGraph|Developer adoption|Monetisation|Agents|Labs' own tools
weights-biases|Weights & Biases (CoreWeave)|data||US|https://wandb.ai|Weights & Biases, owned by CoreWeave, tracks model training experiments.|Tool up AI developers.|Experiment tracking|Developer base|Inside CoreWeave|Cross-selling|Competition
cursor|Cursor (Anysphere)|apps||US|https://cursor.com|Cursor is an AI code editor and one of the fastest-growing AI apps.|Lead AI coding.|Cursor|Developer adoption|Depends on others' models|Agents|Labs' own coding tools
perplexity|Perplexity|apps||US|https://www.perplexity.ai|Perplexity is an AI answer engine and browser.|Challenge search.|Perplexity, Comet|Product|Publisher disputes|Ads and browser|Google
harvey|Harvey|apps||US|https://www.harvey.ai|Harvey sells AI for law firms.|Lead legal AI.|Harvey|Law-firm adoption|Vertical|Professional services|Labs
glean|Glean|apps||US|https://www.glean.com|Glean sells enterprise search and agents.|Be the work assistant.|Glean|Enterprise search|Competition|Agents|Microsoft
sierra|Sierra|apps||US|https://sierra.ai|Sierra builds customer-service AI agents.|Lead customer-service agents.|Sierra agents|Enterprise clients|Competition|Agents|Big vendors
cognition|Cognition|apps||US|https://cognition.ai|Cognition makes Devin, an AI software engineer, and owns Windsurf.|Automate software work.|Devin|Agent focus|Competition|Enterprise|Labs
palantir|Palantir|apps|PLTR|US|https://www.palantir.com|Palantir sells data and AI platforms to governments and companies.|Run AI in operations.|Foundry, AIP|Government ties|Concentration|Commercial AI|Competition
servicenow|ServiceNow|apps|NOW|US|https://www.servicenow.com|ServiceNow sells workflow software with AI agents.|Automate enterprise workflows.|Now Platform|Enterprise base|AI disruption|Agents|Labs
bittensor|Bittensor|dec|||https://bittensor.com|Bittensor is a network of AI subnets rewarded with TAO tokens.|Open AI market.|Subnets|Ecosystem|Quality|Decentralised AI|Big labs
io-net|io.net|dec|||https://io.net|io.net is a decentralised GPU cloud.|Cheaper GPUs.|GPU cloud|Price|Reliability|AI demand|Clouds
akash|Akash Network|dec|||https://akash.network|Akash is a decentralised cloud marketplace for GPUs.|Open GPU marketplace.|Akash|Price|Scale|AI demand|Clouds
render|Render Network|dec|||https://rendernetwork.com|Render is a decentralised GPU network for rendering and AI.|Sell spare GPUs.|Render|Creative users|Small|AI|Clouds
gensyn|Gensyn|dec|||https://www.gensyn.ai|Gensyn builds a network for decentralised model training.|Train models on shared hardware.|Gensyn|Novel|Early|Open training|Centralised labs
aethir|Aethir|dec|||https://aethir.com|Aethir is a decentralised GPU cloud for AI and gaming.|Supply enterprise GPUs.|Aethir|Enterprise focus|Token model|AI demand|Clouds
salesforce|Salesforce|apps|CRM|US|https://www.salesforce.com|Salesforce sells CRM software with Agentforce AI agents.|Lead AI agents in CRM.|Agentforce|Customer base|Seat-based pricing risk|Agents|AI-native rivals
adobe|Adobe|apps|ADBE|US|https://www.adobe.com|Adobe sells creative and document software with Firefly AI.|Keep creatives on Adobe.|Creative Cloud, Firefly|Installed base|AI image rivals|AI features|Disruption"""
cs=[]
extra_src={"openai":["labs","labs_acct"],"anthropic":["labs","labs_acct"],"meta":["capex"],"microsoft":["msft_ai","capex"],"amazon":["capex"],"alphabet":["msft_ai","capex"],"oracle":["capex"],"iren":["iren"],"terawulf":["wulf"],"hut-8":["hut"]}
for line in rows.strip().split("\n"):
    slug,name,g,t,hq,url,summ,aim,prod,s,w,o,th=line.split("|")
    sid=site(slug,url,re.sub(r"\s*\(.*\)","",name))
    cs.append(C(slug,name,G[g],hq or "Global",[L[g]],summ,aim,[(prod,"Live",summ.split(";")[0].split(",")[0][:0] or name)],([s],[w],[o],[th]),[sid]+extra_src.get(slug,[]),ticker=t or None,aliases=[name]))
for c in cs:
    c["products"]=[{"name":c["products"][0]["name"],"status":"Live","what":c["aim"]}]
market={"intro":"AI spending covers infrastructure (chips, servers, data centres), software, services and models. Infrastructure is the largest part, led by hyperscalers' capex.",
 "figures":[{"label":"Worldwide AI spending, 2026","value":"$2.7tn","note":"+49.5% (Gartner forecast)","url":S["gartner_sep"]["url"],"publisher":"Gartner"},
  {"label":"Big four hyperscaler capex, 2026","value":"Up to ~$740bn","note":"Upper-end guidance vs $456bn spent in 2025","url":S["capex"]["url"],"publisher":"MTN Consulting via Mobile World Live"},
  {"label":"Capex in Q3 2026","value":"$208.7bn","note":"Microsoft, Alphabet, Amazon and Meta combined","url":S["q3capex"]["url"],"publisher":"Motley Fool"},
  {"label":"OpenAI and Anthropic run rates","value":"~$50bn / ~$81bn","note":"Late 2026; different accounting (net vs gross)","url":S["labs"]["url"],"publisher":"FourWeekMBA"}],
 "outlook":[{"text":"Gartner forecasts worldwide AI spending of $4 trillion in 2027, 59% of it on infrastructure.","url":S["gartner"]["url"],"publisher":"Gartner"},
  {"text":"Moody's expects hyperscaler capex to close in on $1 trillion in 2027.","url":S["moodys"]["url"],"publisher":"DatacenterDynamics"}]}
finish(S,cs,market,"/home/claude/crypto-research/website/lib/sectorProfiles/ai.json")
