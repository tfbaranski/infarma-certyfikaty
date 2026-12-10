"""Słownik obszarów terapeutycznych. Wzorce działają na tekście małymi literami, bez polskich znaków.
Klucz = tag (#klucz w wyszukiwarce), wartość = (nazwa wyświetlana, lista wyrażeń regularnych).
Edytuj śmiało: po zmianie przebuduj dane (scraper/build.py) – nie trzeba pobierać ponownie."""

AREAS = {
 "kardiologia": ("Kardiologia", [r"kardio", r"\bserc", r"\bechokardio", r"\bekg\b", r"niewydolnosc\w* serca", r"migotani\w* przedsionk", r"nadcisnieni", r"hipertensj", r"arytmi", r"elektrofizjolog", r"wiencow", r"zawal\w* (serca|miesnia)", r"\bcardio", r"\bheart\b", r"lipid", r"cholesterol", r"\bhfref\b|\bhfpef\b", r"kardiomiopat", r"hemodynami"]),
 "onkologia": ("Onkologia", [r"onkolog", r"\bnowotw", r"\brak(a|iem|u)?\b", r"czerniak", r"chemioterap", r"immunoterapi\w* (nowot|onkol)", r"\boncolog", r"\bcancer", r"tumou?r", r"radioterap", r"przerzut", r"\bnsclc\b", r"\bsclc\b", r"mielom", r"glejak", r"mięsak|miesak", r"\bbrca\b"]),
 "hematologia": ("Hematologia", [r"hematolog", r"bialaczk", r"chloniak", r"\bszpiczak", r"\bmielom", r"anemi", r"niedokrwistos", r"hemofili", r"krzepliw", r"zakrzep", r"przeszczep\w* szpik", r"\bcar-?t\b", r"trombocyt", r"\bhaemat|\bhemat"]),
 "diabetologia": ("Diabetologia", [r"diabet", r"cukrzyc", r"insulin", r"glikem", r"\bglp-?1\b", r"\bsglt-?2\b"]),
 "endokrynologia": ("Endokrynologia", [r"endokryn", r"tarczyc", r"hormon", r"przysadk", r"nadnercz", r"osteopor", r"otylos", r"\bobesity", r"endocrin"]),
 "neurologia": ("Neurologia", [r"neurolog", r"\budar", r"padaczk", r"epilep", r"stwardnieni\w* rozsian", r"\bsm\b", r"migren", r"parkinson", r"alzheimer", r"otepieni", r"demencj", r"neuropati", r"\bsma\b", r"rdzeniow\w* zanik", r"\bstroke\b", r"neurolog|neurology", r"neurochirurg"]),
 "psychiatria": ("Psychiatria", [r"psychiatr", r"depresj", r"schizofren", r"\bchad\b", r"dwubiegunow", r"\badhd\b", r"uzaleznien", r"zaburzeni\w* (psych|lekow|nastroj|osobowos)", r"psychoterap", r"psycholog", r"autyzm|\basd\b", r"bezsennos"]),
 "pulmonologia": ("Pulmonologia", [r"pulmonolog", r"pneumonolog", r"\bpluc", r"\bastm", r"\bpochp\b", r"\bcopd\b", r"oddechow", r"mukowiscyd", r"zwloknieni\w* pluc", r"oskrzel", r"torakochirurg|torako", r"\bspirometr", r"\bdrog\w* oddechow"]),
 "alergologia": ("Alergologia", [r"\balergo", r"alergi", r"uczulen", r"pokrzywk", r"anafilaks", r"odczulan", r"immunoterapi\w* alergen"]),
 "gastroenterologia": ("Gastroenterologia", [r"gastroenterolog", r"gastrolog", r"\bjelit", r"crohn", r"wrzodziejac", r"\bibd\b", r"\bibs\b", r"endoskop", r"kolonoskop", r"przewod\w* pokarm", r"zoladk", r"trzustk", r"refluks", r"\bgerd\b", r"\bgastro"]),
 "hepatologia": ("Hepatologia", [r"hepatolog", r"watrob", r"\bhcv\b", r"\bhbv\b", r"wzw\b", r"zapaleni\w* watrob", r"marskos", r"\bmasld\b|\bnafld\b"]),
 "nefrologia": ("Nefrologia", [r"nefrolog", r"\bnerk", r"dializ", r"\bpchn\b", r"\bckd\b", r"przeszczep\w* nerk", r"kidney"]),
 "urologia": ("Urologia", [r"\burolog", r"prostat", r"pecherz", r"nietrzymani\w* moczu", r"\bandrolog", r"erekc"]),
 "ginekologia": ("Ginekologia i położnictwo", [r"ginekolog", r"polozni", r"perinatolog", r"\bciaz", r"ciezarn", r"menopauz", r"endometrioz", r"antykoncep", r"nieplodnos", r"rozrod", r"\bivf\b|in vitro", r"szyjk\w* macicy", r"jajnik", r"\bpcos\b", r"urouroginek|uroginek", r"\bgynec|\bobstet", r"cesarsk", r"porod"]),
 "pediatria": ("Pediatria", [r"pediatr", r"\bdziec", r"dzieci", r"niemowl", r"noworod", r"neonatolog", r"\bpaediatr|\bpediatric", r"mlodziez", r"wcześniak|wczesniak", r"dzieciec"]),
 "reumatologia": ("Reumatologia", [r"reumat", r"rheumat", r"zapaleni\w* staw", r"\brzs\b", r"\bluszczycow\w* zapal", r"\btoczen", r"\bsle\b", r"zesztywniaj", r"\bdna\b moczan|dna moczanow", r"\beular\b", r"\bacr\b", r"twardzin", r"zapaleni\w* naczyn"]),
 "dermatologia": ("Dermatologia", [r"dermatolog", r"\bskor", r"luszczyc", r"atopow\w* zapal", r"\bazs\b", r"tradzik", r"wenerolog", r"trychologi", r"lysienie|lysieni", r"\bderma", r"\bczerniak"]),
 "okulistyka": ("Okulistyka", [r"okulist", r"\boczn", r"\boka\b|\boko\b|\boczu\b", r"siatkowk", r"jaskr", r"zacm", r"\bamd\b", r"rogowk", r"\bcornea", r"ophthalm", r"retin", r"\bwzrok"]),
 "laryngologia": ("Otorynolaryngologia", [r"laryngolog", r"otolaryng", r"otorynolaryng", r"\borl\b", r"\bsluch", r"audiolog", r"foniatr", r"zatok", r"\bnos(a|ie|owy|owej|owe)?\b", r"krtan", r"rynolog|rynoplast", r"glowy i szyi"]),
 "ortopedia": ("Ortopedia i traumatologia", [r"ortoped", r"traumatolog", r"\bstaw\w* (biodr|kolan|barkow|skokow)", r"endoprotez|protezoplast", r"artroskop", r"kregoslup", r"\bzlaman", r"\bkosc", r"\bsciegn", r"narzad\w* ruchu", r"\bmskl?\b", r"\bortho"]),
 "chirurgia": ("Chirurgia", [r"chirurg", r"laparoskop", r"operacyjn", r"\bsurg", r"\bprzepuklin", r"bariatr", r"\brobot", r"szw(y|ow)\b|szycie"]),
 "anestezjologia": ("Anestezjologia i intensywna terapia", [r"anestezj", r"intensywn\w* terap", r"\bznieczul", r"\bsepsa|sepsy|septycz", r"\boiot\b", r"wentylacj", r"\bresuscytac", r"\bicu\b", r"\banaest|\banest"]),
 "medycyna-ratunkowa": ("Medycyna ratunkowa", [r"ratunkow", r"ratownic", r"\bsor\b", r"\bnagl\w* stan", r"\bstan\w* nagl", r"\burazow", r"\bemergency", r"\bals\b|\bbls\b|\bpals\b", r"reanimac"]),
 "choroby-zakazne": ("Choroby zakaźne", [r"zakazn", r"infekc", r"\bhiv\b", r"\baids\b", r"\bszczepi", r"wakcyn", r"antybiot", r"bakteri", r"wirus", r"grzybic", r"\bcovid", r"\brsv\b", r"grypa|grypy", r"borelioz", r"\bsepsa", r"zakazen", r"infectio", r"antymikrob", r"\bgruzlic"]),
 "immunologia": ("Immunologia", [r"immunolog", r"niedobor\w* odpornos", r"autoimmun", r"\bpid\b", r"immunoglobulin", r"odpornos"]),
 "radiologia": ("Radiologia i diagnostyka obrazowa", [r"radiolog", r"\busg\b", r"ultrasonograf", r"ultrasound", r"tomograf", r"rezonans", r"\bmri?\b", r"\btk\b", r"obrazow", r"\bdoppler", r"\bmammograf", r"\bpet\b", r"rentgen|\brtg\b", r"medycyn\w* nuklearn", r"echokardiograf|\becho\b", r"\bpocus\b"]),
 "medycyna-rodzinna": ("Medycyna rodzinna / POZ", [r"rodzinn\w* (medycyn|lekar)", r"medycyn\w* rodzinn", r"\bpoz\b", r"podstawow\w* opiek", r"lekarz\w* rodzinn", r"\bprimary care", r"medycyn\w* ogoln", r"praktyk\w* lekarsk"]),
 "interna": ("Choroby wewnętrzne", [r"chorob\w* wewnetrzn", r"\binterni", r"\binterna\b", r"\binternal medicine", r"multidyscyplinarn\w* intern"]),
 "geriatria": ("Geriatria", [r"geriatr", r"senior", r"\bstarsz\w* (osob|pacjent|wiek)", r"\bwiek\w* podeszl", r"gerontolog"]),
 "stomatologia": ("Stomatologia", [r"stomatolog", r"\bdent", r"\bzeb(y|ow|a|ami|ach|ie)?\b", r"ortodon", r"periodont", r"endodon", r"implantolog", r"protetyk", r"jamy ustnej", r"szczekow|twarzowo-szczek"]),
 "farmacja": ("Farmacja i farmakoterapia", [r"farmaceut", r"farmacj", r"apteka|aptek", r"farmakoterap", r"farmakolog", r"\bpharma", r"interakcj\w* lek", r"opieka farmaceut"]),
 "rehabilitacja": ("Rehabilitacja i fizjoterapia", [r"rehabilit", r"fizjoterap", r"fizykoterap", r"\bfizjo"]),
 "medycyna-estetyczna": ("Medycyna estetyczna", [r"estetyczn", r"\btoksyn\w* botulin", r"\bbotoks|\bbotox", r"wypelniac", r"\bkwas\w* hialuron", r"anti-?aging", r"aesthetic"]),
 "choroby-rzadkie": ("Choroby rzadkie", [r"chorob\w* rzadk", r"\brare disease", r"\bultrarzadk", r"\bsma\b", r"\bdmd\b|duchenne", r"fabry", r"gaucher", r"mukopolisachar", r"\bmps\b", r"pompe", r"amyloidoz", r"\bhae\b|obrzek\w* naczynioruch", r"lizosomaln"]),
 "transplantologia": ("Transplantologia", [r"transplant", r"przeszczep"]),
 "leczenie-bolu": ("Leczenie bólu", [r"\bbol(u|em|ow|owy|owe|owych|e)?\b", r"\bbolesn", r"migren", r"\bpain\b", r"analgez", r"opioid"]),
 "angiologia": ("Angiologia i chirurgia naczyniowa", [r"angiolog", r"naczyni\w* (krwionos|obwodow)", r"chirurgi\w* naczyn", r"\btetnic", r"\bzyl", r"\bzylak", r"vascular", r"flebolog", r"miazdzyc", r"\btetniak", r"limfolog|obrzek\w* limfat"]),
 "medycyna-sportowa": ("Medycyna sportowa", [r"sportow", r"\bsport\b", r"\bsports medicine"]),
 "zywienie": ("Żywienie i dietetyka", [r"zywieni", r"dietety", r"\bdiet", r"\bnutri", r"zywieniow", r"zywienie kliniczn", r"\bmikrobiom", r"probiot", r"suplement"]),
 "medycyna-pracy": ("Medycyna pracy", [r"medycyn\w* pracy", r"orzecznict", r"\boccupational"]),
 "patomorfologia": ("Patomorfologia i diagnostyka laboratoryjna", [r"patomorfolog", r"\bpatolog", r"histopatolog", r"cytolog", r"laborator", r"diagnosty\w* laborator", r"biomarker", r"\bbiopsj"]),
 "genetyka": ("Genetyka", [r"genety", r"\bgenom", r"\bmolekularn", r"\bngs\b", r"\bsekwencjon", r"mutacj"]),
 "pielegniarstwo": ("Pielęgniarstwo i położnictwo (zawód)", [r"pielegniar", r"\bpoloz\w*\b(?! ginek)", r"\bopiek\w* nad (ran|pacjent)", r"leczeni\w* ran", r"\brany\b|\bran przewlek"]),
 "seksuologia": ("Seksuologia", [r"seksuolog", r"seksualn"]),
 "medycyna-paliatywna": ("Medycyna paliatywna", [r"paliatyw", r"hospicj"]),
}

# Pola tekstowe rekordu, na których dopasowanie od razu przypisuje obszar
STRONG_FIELDS = ("event_name", "organisers")
TEXT_MIN_HITS = 4          # min. trafień w programie, żeby przypisać obszar z samego programu
TEXT_REL = 0.35            # i co najmniej taki ułamek trafień najczęstszego obszaru
TEXT_MAX_AREAS = 4         # maks. obszarów z samego programu
