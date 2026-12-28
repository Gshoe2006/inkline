"""Word search: words hidden in a grid of letters, each exactly once, with a list to tick off.

Ported line for line from index.html (wordPool, makeWordSearch, genWords), so a seed gives the same
puzzle as Inkline 2.x. tests/test_words.py checks this against recordings of the JavaScript.

Words come from a theme (a seeded pick) or your own list (all of it). They are hidden longest first,
across and down at low complexity and up to all eight directions at the highest, crossing where
their letters agree. The gaps get random letters; a fill that accidentally spells a listed word a
second time is redone, so every word appears exactly once. Words too long for the grid, or hidden
inside another listed word (RAIN in RAINBOW, SUN backwards in VENUS), are left out and reported.
"""

import math
import re

from ..rng import pick
from .. import i18n, words_ko, words_zh
from ..i18n import tr
from ..listsep import COMMAS, SEMICOLONS

THEMES = {
    "animals": "cat dog horse tiger zebra rabbit monkey giraffe lion bear mouse sheep goat duck frog owl eagle panda koala otter camel hippo snake turtle wolf fox",
    "ocean": "wave shell crab whale shark coral octopus dolphin seal tide sand reef squid kelp starfish jellyfish lobster anchor boat pearl salt clam",
    "space": "star moon planet comet rocket orbit galaxy saturn mars venus earth jupiter asteroid nebula alien sun meteor crater astronaut telescope",
    "food": "apple bread cheese pizza pasta soup salad banana grape mango carrot rice honey cookie muffin peach lemon toast butter pear plum",
    "weather": "rain snow wind cloud storm sunny thunder fog hail frost rainbow breeze mist sleet heat chilly drizzle tornado",
    "sports": "soccer tennis golf hockey rugby cycling skating skiing rowing boxing karate surfing archery baseball cricket diving judo running",
    "autumn": "leaf acorn conker pumpkin harvest apple squirrel hedgehog mushroom rake wind orange brown scarf "
              "boots school pencil satchel berry chestnut hay owl misty puddle",
    "halloween": "pumpkin ghost bat witch broom cat costume mask candy sweets spider web moon owl lantern cauldron "
                 "potion wizard skeleton monster spooky party treat night hat",
    "winter": "snow ice cold scarf mitten hat coat sledge jumper glove frost fire cocoa boots igloo skate penguin "
              "icicle present star candle blanket holly robin december",
    "spring": "flower tulip daffodil lamb chick nest egg bunny rain puddle blossom bee butterfly seed bud garden "
              "grass lily bird duckling umbrella frog sprout april",
    "summer": "sun beach sand bucket spade shell wave swim cone lolly picnic holiday hat goggles kite camping tent "
              "boat island seaside lemonade watermelon flipflops shorts july",
    "sight1": "and big blue can come down find for funny help jump little look make not one play run said see the "
              "two where yellow you all are black brown but did eat four good have like must now out please",
    "sight2": "after again could every fly from give going had has her him how just know live may once open over "
              "put some stop take thank walk always around because been before best both buy call does fast first "
              "found sleep",
    "sight3": "about better bring carry clean cut done draw drink eight fall far full grow hold hot hurt keep kind "
              "laugh light long much myself never only own pick seven shall show six small start ten today together "
              "try warm",
}
# The same themes in Spanish, used when Inkline is in Spanish (words keep Ñ; other accents come off, as Spanish
# word searches print them)
THEMES_ES = {
    "animals": "gato perro caballo tigre cebra conejo mono jirafa leon oso raton oveja cabra pato rana buho aguila "
               "panda koala nutria camello hipopotamo serpiente tortuga lobo zorro pingüino ardilla",
    "ocean": "ola concha cangrejo ballena tiburon coral pulpo delfin foca marea arena arrecife calamar alga estrella "
             "medusa langosta ancla barco perla sal almeja",
    "space": "estrella luna planeta cometa cohete orbita galaxia saturno marte venus tierra jupiter asteroide "
             "nebulosa extraterrestre sol meteorito crater astronauta telescopio",
    "food": "manzana pan queso pizza pasta sopa ensalada platano uva mango zanahoria arroz miel galleta fresa "
            "durazno limon tostada mantequilla pera ciruela piña",
    "weather": "lluvia nieve viento nube tormenta sol trueno niebla granizo escarcha arcoiris brisa neblina calor frio "
               "llovizna tornado",
    "sports": "futbol tenis golf hockey rugby ciclismo patinaje esqui remo boxeo karate surf arqueria beisbol criquet "
              "buceo judo carrera",
    "autumn": "hoja bellota castaña calabaza cosecha manzana ardilla erizo hongo rastrillo viento naranja marron "
              "bufanda botas colegio lapiz mochila uva nuez paja buho niebla charco",
    "halloween": "calabaza fantasma murcielago bruja escoba gato disfraz mascara caramelo araña linterna luna buho "
                 "farol caldero pocion mago esqueleto monstruo fiesta noche sombrero vela dulce",
    "winter": "nieve hielo frio bufanda guantes gorro abrigo trineo muñeco copo escarcha fuego chocolate botas iglu "
              "patines pingüino carambano regalo estrella vela manta chimenea diciembre",
    "spring": "flor tulipan margarita cordero pollito nido huevo conejo lluvia charco abeja mariposa semilla jardin "
              "hierba arcoiris pajaro patito paraguas rana brote abril primavera",
    "summer": "sol playa arena balde pala concha ola nadar helado picnic vacaciones gorra lentes cometa tienda barco "
              "isla castillo limonada sandia chanclas piscina julio toalla",
    "sight1": "las casa mamá papá sol mesa pato oso ama mira come dame sube baja amigo niño niña gato perro agua "
              "luna leche pelota rojo azul hola mano dedo pie",
    "sight2": "que con por para pero más muy está son tiene hay como cuando donde aquí allí hoy ayer bien mal "
              "grande chico bonito nuevo todo mucho poco otro hacer decir ver dar",
    "sight3": "también siempre nunca después antes entonces porque mientras durante contra sobre entre hacia desde "
              "hasta mismo cada cosa tiempo mundo vida año día parte persona lugar momento trabajo escuela juntos",
}
THEMES_FR = {
    "animals": "chat chien cheval tigre zèbre lapin singe girafe lion ours souris mouton chèvre canard grenouille "
               "hibou aigle panda koala loutre chameau serpent tortue loup renard pingouin écureuil",
    "ocean": "vague coquillage crabe baleine requin corail pieuvre dauphin phoque marée sable récif calmar algue "
             "oursin méduse homard ancre bateau perle sel moule",
    "space": "étoile lune planète comète fusée orbite galaxie saturne mars vénus terre jupiter astéroïde nébuleuse "
             "soleil météorite cratère astronaute télescope satellite",
    "food": "pomme pain fromage pizza pâtes soupe salade banane raisin mangue carotte riz miel biscuit gâteau "
            "pêche citron tartine beurre poire prune ananas",
    "weather": "pluie neige vent nuage orage soleil tonnerre brouillard grêle givre flocon brise rosée chaleur froid "
               "bruine tornade éclair tempête",
    "sports": "football tennis golf hockey rugby vélo patinage ski aviron boxe karaté surf judo natation course "
              "basket danse escrime voile plongée",
    "autumn": "feuille gland marron citrouille récolte pomme écureuil hérisson champignon râteau vent orange "
              "écharpe bottes école crayon cartable mûre noisette châtaigne hibou brouillard flaque raisin",
    "halloween": "citrouille fantôme chouette sorcière balai chat déguisement masque bonbon araignée toile lune hibou "
                 "lanterne chaudron potion sorcier squelette monstre fête nuit chapeau bougie",
    "winter": "neige glace froid écharpe moufle bonnet manteau luge bonhomme flocon givre feu chocolat bottes igloo "
              "patins pingouin glaçon cadeau étoile bougie couverture sapin décembre",
    "spring": "fleur tulipe jonquille agneau poussin nid oeuf lapin pluie flaque abeille papillon graine bourgeon "
              "potager herbe pâquerette oiseau caneton averse grenouille avril cerisier",
    "summer": "soleil plage sable seau pelle coquillage vague nager glace maillot vacances chapeau lunettes parasol "
              "camping tente bateau île château limonade pastèque tongs piscine juillet serviette",
    "sight1": "les des moi toi lui elle papa maman chat chien maison école ami jouer voir dans sur avec pour qui "
              "non oui petit grand rouge bleu jaune vert bébé lit",
    "sight2": "que pas mais plus très tout bien aussi alors comme être avoir faire dire aller venir prendre donner "
              "veut peut fait sont avait était nous vous ils elles leur cette",
    "sight3": "toujours jamais souvent encore déjà depuis pendant parce quand pourquoi beaucoup peu chaque autre "
              "même quelque chose temps monde matin année enfant famille travail ensemble devant derrière",
}
THEMES_PT = {
    "animals": "gato cachorro cavalo tigre zebra coelho macaco girafa leão urso rato ovelha cabra pato sapo coruja "
               "águia panda coala lontra camelo tartaruga cobra lobo raposa onça jacaré",
    "ocean": "onda concha caranguejo baleia tubarão coral polvo golfinho foca maré areia recife lula alga lagosta "
             "âncora barco pérola sal marisco peixe praia navio ilha",
    "space": "estrela lua planeta cometa foguete órbita galáxia saturno marte vênus terra júpiter asteroide "
             "nebulosa sol meteoro cratera astronauta telescópio satélite céu universo",
    "food": "maçã pão queijo pizza macarrão sopa salada banana uva manga cenoura arroz feijão mel biscoito bolo "
            "pêssego limão torrada manteiga pera ameixa abacaxi milho ovo leite",
    "weather": "chuva neve vento nuvem tempestade sol trovão neblina granizo geada brisa garoa calor frio tornado "
               "relâmpago raio orvalho nublado poça furacão",
    "sports": "futebol tênis golfe hóquei rúgbi ciclismo patinação esqui remo boxe caratê surfe beisebol natação "
              "judô corrida vôlei basquete handebol skate ginástica",
    "autumn": "outono folha vento abóbora maçã colheita galho árvore castanha cogumelo amarelo laranja marrom "
              "rastelo esquilo noz milho espantalho cachecol casaco chuva bota uva pinha",
    "halloween": "bruxa fantasma abóbora morcego vassoura caldeirão aranha teia gato máscara fantasia doce bala "
                 "travessura caveira esqueleto múmia vampiro lua coruja castelo vela poção chapéu lanterna noite",
    "winter": "inverno neve frio gelo floco trenó cachecol luva gorro casaco lareira chocolate sopa pinguim urso "
              "esqui patins geada nevasca bota cobertor iglu pijama",
    "spring": "primavera flor borboleta abelha jardim semente broto ninho passarinho chuva grama folha sol pétala "
              "rosa margarida joaninha minhoca coelho girassol tulipa piquenique lagarta verde",
    "summer": "verão praia sol mar areia sorvete piscina férias chapéu óculos calor toalha balde concha onda "
              "castelo bermuda chinelo picolé melancia coco pipa barco suco",
    "sight1": "uma casa mamãe papai sol bola pato gato cachorro vovó vovô dedo mão água leite azul vermelho amarelo "
              "menino menina amigo olha come dia lua rua sim não",
    "sight2": "que com por para mas mais muito está são tem logo quando onde aqui ali hoje bem grande feliz bonito "
              "novo todo pouco outro fazer dizer ver dar",
    "sight3": "também sempre nunca depois antes então porque enquanto durante contra sobre entre desde até mesmo "
              "cada coisa tempo mundo vida ano parte pessoa lugar momento trabalho escola juntos",
}
THEMES_DE = {
    "animals": "katze hund pferd tiger zebra hase affe giraffe löwe bär maus schaf ziege ente frosch eule adler "
               "panda koala otter kamel nilpferd schlange igel wolf fuchs pinguin",
    "ocean": "welle muschel krebs wal hai koralle krake delfin robbe ebbe flut sand riff tintenfisch alge seestern "
             "qualle hummer anker boot perle salz insel strand",
    "space": "stern mond planet komet rakete galaxie saturn mars venus erde jupiter asteroid nebel sonne meteor "
             "krater astronaut teleskop weltall raumschiff satellit",
    "food": "apfel brot käse pizza nudeln suppe salat banane traube mango karotte reis honig keks kuchen pfirsich "
            "zitrone butter birne pflaume ananas milch",
    "weather": "regen schnee wind wolke sturm sonnig donner nebel hagel frost regenbogen brise tau hitze kälte "
               "nieselregen tornado blitz gewitter",
    "sports": "fußball tennis golf hockey rugby radfahren eislauf ski rudern boxen karate surfen judo schwimmen "
              "laufen basketball tanzen turnen segeln reiten",
    "autumn": "herbst blatt laub kastanie eichel pilz drachen apfel kürbis igel wald nebel regen wind ernte nuss "
              "baum stiefel schal laterne",
    "halloween": "kürbis hexe geist gespenst besen kessel spinne fledermaus kerze maske mond eule katze vampir monster "
                 "grusel kostüm süßes schloss zauber nacht skelett",
    "winter": "schnee eis frost schlitten schal mütze handschuh flocke kälte kamin ofen tee pinguin eisbär "
              "schneemann iglu eiszapfen ski stern winter decke kakao",
    "spring": "frühling blume tulpe knospe blüte vogel nest ei küken lamm hase biene regen sonne garten gras wiese "
              "marienkäfer raupe ostern samen",
    "summer": "sommer sonne strand meer sand eis urlaub hitze badehose welle muschel zelt picknick schwimmen "
              "sonnenhut ferien melone erdbeere grillen boot",
    "sight1": "und ich bin ist eine die der das mit auf wir ihr sie Mama Papa Oma Opa Ball Katze Haus rot blau gelb "
              "grün nein",
    "sight2": "nicht auch noch nur sehr gut hat haben sein kann will muss geht kommt macht sagt sieht spielt heute "
              "dann wenn weil aber oder alle viel klein groß neu",
    "sight3": "immer wieder schon vielleicht zusammen manchmal zuerst später gestern morgen danach weiter bitte "
              "danke wirklich natürlich jeder etwas nichts warum welche Schule Freund Kinder Mutter Vater Wasser "
              "Stadt",
}
THEMES_IT = {
    "animals": "gatto cane cavallo tigre zebra coniglio scimmia giraffa leone orso topo pecora capra anatra rana gufo "
               "aquila panda koala lontra cammello ippopotamo serpente riccio lupo volpe pinguino elefante",
    "ocean": "onda conchiglia granchio balena squalo corallo polpo delfino foca marea sabbia scoglio calamaro alga "
             "stella medusa aragosta ancora barca perla sale isola spiaggia pesce",
    "space": "stella luna pianeta cometa razzo galassia saturno marte venere terra giove asteroide nebulosa sole "
             "meteora cratere astronauta telescopio spazio astronave satellite orbita",
    "food": "mela pane formaggio pizza pasta minestra insalata banana uva mango carota riso miele biscotto torta "
            "pesca limone burro pera prugna ananas latte gelato fragola",
    "weather": "pioggia neve vento nuvola tempesta sole tuono nebbia grandine brina arcobaleno brezza rugiada caldo "
               "freddo pioviggine tornado fulmine temporale ombrello",
    "sports": "calcio tennis golf hockey rugby ciclismo pattinaggio sci canottaggio pugilato karate surf judo nuoto "
              "corsa pallacanestro danza ginnastica vela equitazione pallavolo",
    "autumn": "autunno foglia castagna ghianda fungo aquilone mela zucca riccio bosco nebbia pioggia vento raccolto "
              "noce albero stivali sciarpa vendemmia uva ottobre",
    "halloween": "zucca strega fantasma scopa calderone ragno pipistrello candela maschera luna gufo gatto vampiro "
                 "mostro paura costume caramelle castello magia notte scheletro mummia",
    "winter": "neve ghiaccio gelo slittino sciarpa berretto guanti fiocco freddo camino stufa pinguino orso "
              "pupazzo igloo ghiacciolo sci stella inverno coperta cioccolata dicembre",
    "spring": "primavera fiore tulipano gemma bocciolo uccello nido uovo pulcino agnello coniglio ape pioggia sole "
              "giardino erba prato coccinella bruco seme farfalla margherita",
    "summer": "estate sole spiaggia mare sabbia gelato vacanze caldo costume onda conchiglia tenda picnic nuoto "
              "cappello occhiali anguria fragola secchiello barca ombrellone",
    "sight1": "una lui lei noi voi loro mamma papà nonno nonna casa sole mare cane gatto palla mano rosso blu "
              "ciao bimbo pane latte gioco luna",
    "sight2": "che non con per più molto anche come quando dove oggi ieri bene male grande piccolo bello nuovo "
              "tutto poco altro fare dire vedere andare",
    "sight3": "sempre mai dopo prima allora perché mentre insieme ancora qualche ogni niente domani adesso spesso "
              "forse davvero grazie scuola amico bambini acqua città famiglia mattina",
}
THEMES_NL = {
    "animals": "kat hond paard tijger zebra konijn aap giraf leeuw beer muis schaap geit eend kikker uil adelaar "
               "panda koala otter kameel nijlpaard slang egel wolf vos pinguïn koe varken haas",
    "ocean": "golf schelp krab walvis haai koraal octopus dolfijn zeehond eb vloed zand rif inktvis zeewier zeester "
             "kwal kreeft anker boot parel zout eiland strand duin meeuw",
    "space": "ster maan planeet komeet raket melkweg saturnus mars venus aarde jupiter zon meteoor krater astronaut "
             "telescoop heelal satelliet baan neptunus uranus ruimte",
    "food": "appel brood kaas pizza pasta soep salade banaan druif mango wortel rijst honing koekje taart perzik "
            "citroen boter peer pruim ananas melk ei tomaat",
    "weather": "regen sneeuw wind wolk storm zonnig donder mist hagel vorst regenboog bries dauw hitte kou motregen "
               "tornado bliksem onweer ijzel",
    "sports": "voetbal tennis golf hockey rugby fietsen schaatsen skiën roeien boksen karate surfen judo zwemmen "
              "hardlopen basketbal dansen turnen zeilen paardrijden korfbal",
    "autumn": "herfst blad bladeren kastanje eikel paddenstoel vlieger appel pompoen egel bos mist regen wind oogst "
              "noot boom laarzen sjaal lantaarn eekhoorn",
    "halloween": "pompoen heks geest spook bezem ketel spin vleermuis kaars masker maan uil kat vampier monster "
                 "griezel kostuum snoep kasteel toverstaf nacht skelet",
    "winter": "sneeuw ijs vorst slee sjaal muts handschoen vlok kou haard kachel thee ijsbeer sneeuwpop iglo "
              "ijspegel ski ster winter deken schaatsen kerst",
    "spring": "lente bloem tulp knop bloesem vogel nest ei kuiken lam haas bij regen zon tuin gras wei vlinder rups "
              "pasen zaadje narcis",
    "summer": "zomer zon strand zee zand ijsje vakantie hitte zwembad golf schelp tent picknick zwemmen zonnehoed "
              "meloen aardbei barbecue boot zonnebril",
    "sight1": "ben het een nee mama papa oma opa bal kat vis huis rood blauw geel wij jij zij maan hond boom "
              "auto zon bed deur pop",
    "sight2": "niet ook nog maar heel goed heeft hebben zijn kan wil moet gaat komt maakt zegt ziet speelt vandaag "
              "dan als want alle veel klein groot nieuw",
    "sight3": "altijd weer misschien samen soms eerst later gisteren morgen daarna verder alsjeblieft bedankt echt "
              "natuurlijk iedereen iets niets waarom welke school vriend kinderen moeder vader water stad",
}
# Polish and Swedish: their own letters kept (Ł, Ż, Å, Ö...), as their alphabets have them
THEMES_PL = {
    "animals": "kot pies koń tygrys zebra królik małpa żyrafa lew niedźwiedź mysz owca koza kaczka żaba sowa orzeł "
               "panda koala wydra wielbłąd hipopotam wąż żółw wilk lis jeż krowa świnia zając",
    "ocean": "fala muszla krab wieloryb rekin koral ośmiornica delfin foka plaża piasek rafa kałamarnica glon "
             "rozgwiazda meduza homar kotwica łódź perła sól wyspa mewa statek latarnia",
    "space": "gwiazda księżyc planeta kometa rakieta orbita galaktyka saturn mars wenus ziemia jowisz asteroida "
             "mgławica kosmita słońce meteor krater astronauta teleskop satelita kosmos",
    "food": "jabłko chleb ser pizza makaron zupa sałatka banan winogrono mango marchewka ryż miód ciastko babeczka "
            "brzoskwinia cytryna grzanka masło gruszka śliwka pierogi mleko jajko pomidor",
    "weather": "deszcz śnieg wiatr chmura burza słońce grzmot mgła grad szron tęcza wietrzyk rosa upał mróz mżawka "
               "tornado błyskawica ulewa zamieć",
    "sports": "piłka tenis golf hokej rugby kolarstwo łyżwiarstwo narciarstwo wioślarstwo boks karate surfing "
              "łucznictwo pływanie judo bieganie koszykówka siatkówka taniec gimnastyka żeglarstwo",
    "autumn": "jesień liść żołądź kasztan dynia zbiory jabłko wiewiórka jeż grzyb grabie wiatr szalik kalosze "
              "szkoła ołówek plecak jarzębina orzech sowa mgła kałuża parasol latawiec wrzesień",
    "halloween": "dynia duch nietoperz czarownica miotła kot przebranie maska cukierek słodycze pająk pajęczyna "
                 "księżyc sowa lampion kocioł eliksir czarodziej szkielet potwór strach zabawa noc kapelusz zamek wampir",
    "winter": "śnieg lód zimno szalik rękawiczka czapka kurtka sanki sweter szron ogień kakao kozaki igloo łyżwy "
              "pingwin sopel prezent gwiazdka świeca koc choinka bałwan grudzień mróz",
    "spring": "wiosna kwiat tulipan żonkil jagnię kurczątko gniazdo jajko zajączek deszcz kałuża pąk pszczoła motyl "
              "nasiono ogród trawa konwalia ptak kaczuszka żaba kiełek kwiecień bocian przebiśnieg",
    "summer": "lato słońce plaża piasek wiadro łopatka muszla fala pływanie lody piknik wakacje kapelusz okulary "
              "latawiec biwak namiot łódka wyspa morze lemoniada arbuz klapki lipiec truskawka",
    "sight1": "mama tata dom kot pies oko las ryba woda mleko piłka lalka auto rower brat siostra jest nie tak ten "
              "ona oni ale dla mały duży",
    "sight2": "bardzo dobrze teraz dzisiaj wczoraj jutro gdzie kiedy dlaczego dużo mało zawsze często nigdy razem "
              "może trzeba chcę mogę lubię idę widzę mówię robię jeszcze potem także który",
    "sight3": "przecież właśnie naprawdę wszystko nikt ktoś coś nic każdy wiele kilka między podczas ponieważ "
              "dlatego chociaż zamiast szkoła przyjaciel rodzina dzieci miasto rano wieczór pytanie odpowiedź historia",
}
THEMES_SV = {
    "animals": "katt hund häst tiger zebra kanin apa giraff lejon björn mus får get anka groda uggla örn panda koala "
               "utter kamel flodhäst orm sköldpadda varg räv igelkott ko gris hare älg",
    "ocean": "våg snäcka krabba val haj korall bläckfisk delfin säl tidvatten sand rev alg sjöstjärna manet hummer "
             "ankare båt pärla salt ebb strand mås fyr",
    "space": "stjärna måne planet komet raket bana galax saturnus mars venus jorden jupiter asteroid nebulosa "
             "rymdvarelse sol meteor krater astronaut teleskop satellit rymden",
    "food": "äpple bröd ost pizza pasta soppa sallad banan druva mango morot ris honung kaka muffin persika citron "
            "smör päron plommon mjölk ägg tomat pannkaka kanelbulle",
    "weather": "regn snö vind moln storm sol åska dimma hagel frost regnbåge bris dagg värme kyla duggregn tornado "
               "blixt slask halka",
    "sports": "fotboll tennis golf hockey rugby cykling skridsko skidor rodd boxning karate surfing bågskytte simning "
              "judo löpning basket innebandy dans gymnastik segling",
    "autumn": "höst löv ekollon kastanj pumpa skörd äpple ekorre igelkott svamp kratta vind halsduk stövlar skola "
              "penna ryggsäck lingon nöt uggla dimma vattenpöl paraply drake september",
    "halloween": "pumpa spöke fladdermus häxa kvast katt dräkt mask godis spindel spindelnät måne uggla lykta kittel "
                 "trolldryck trollkarl skelett monster läskig fest natt hatt slott vampyr",
    "winter": "snö is kyla halsduk vante mössa jacka pulka tröja frost eld kakao stövlar igloo skridskor pingvin "
              "istapp julklapp stjärna ljus filt julgran snögubbe december tomte",
    "spring": "vår blomma tulpan påsklilja lamm kyckling fågelbo ägg kanin regn vattenpöl knopp bi fjäril frö "
              "trädgård gräs liljekonvalj fågel ankunge groda grodd april vitsippa",
    "summer": "sommar sol strand sand hink spade snäcka våg bad glass picknick semester hatt solglasögon drake tält "
              "båt hav saft vattenmelon jordgubbe midsommar shorts juli",
    "sight1": "och jag hon han den det men inte mamma pappa hus katt hund bil boll sol röd blå gul stor liten har "
              "kan ser vill här där",
    "sight2": "efter igen kunde varje från gav går hade henne honom hur bara vet bor kanske öppna över några stopp "
              "tack alltid runt eftersom innan bäst båda köpa ringa snabbt första hittade sova",
    "sight3": "bättre hämta bära städa rita dricka åtta falla långt full växa hålla varm skratta ljus lång mycket "
              "själv aldrig egen plocka sju visa sex börja tio idag tillsammans försöka snäll",
}
# Ukrainian and Russian: Cyrillic, as the alphabets have it. A Ukrainian word with an apostrophe (м'яч) is listed as
# written and hidden without it (МЯЧ), as Ukrainian crosswords write it; Russian ё is written in the list (ёжик) and
# as Е in the grid, as Russian puzzles do
THEMES_UK = {
    "animals": "кіт собака кінь тигр зебра кролик мавпа жираф лев ведмідь миша вівця коза качка жаба сова орел "
               "панда коала видра верблюд бегемот змія черепаха вовк лисиця їжак корова свиня заєць",
    "ocean": "хвиля мушля краб кит акула корал восьминіг дельфін тюлень пляж пісок риф кальмар медуза омар якір "
             "човен перлина сіль острів чайка корабель маяк берег",
    "space": "зірка місяць планета комета ракета орбіта галактика сатурн марс венера земля юпітер астероїд "
             "туманність прибулець сонце метеор кратер космонавт телескоп супутник космос",
    "food": "яблуко хліб сир піца макарони суп салат банан виноград манго морква каша мед печиво кекс персик лимон "
            "тост масло груша слива вареники молоко яйце помідор борщ",
    "weather": "дощ сніг вітер хмара буря сонце грім туман град іній веселка ожеледь роса спека мороз мряка торнадо "
               "блискавка злива хуртовина",
    "sports": "футбол теніс гольф хокей регбі велоспорт ковзани лижі веслування бокс карате серфінг шахи плавання "
              "дзюдо біг баскетбол волейбол танці гімнастика вітрильництво",
    "autumn": "осінь листок жолудь каштан гарбуз урожай яблуко білка їжак гриб граблі вітер шарф чоботи школа "
              "олівець рюкзак горобина горіх сова туман калюжа парасолька вересень жовтень",
    "halloween": "гарбуз привид кажан відьма мітла кіт костюм маска цукерка солодощі павук павутина місяць сова "
                 "ліхтар казан зілля чарівник скелет монстр страх свято ніч капелюх замок вампір",
    "winter": "сніг лід холод шарф рукавиця шапка куртка санчата светр іній вогонь какао чоботи іглу ковзани "
              "пінгвін бурулька подарунок зірка свічка ковдра ялинка лижі грудень мороз",
    "spring": "весна квітка тюльпан нарцис ягня курча гніздо яйце зайчик дощ калюжа брунька бджола метелик насіння "
              "сад трава конвалія пташка каченя жаба паросток квітень лелека пролісок",
    "summer": "літо сонце пляж пісок відерце лопатка мушля хвиля плавання морозиво пікнік канікули капелюх окуляри "
              "м'яч намет човен острів море лимонад кавун шльопанці липень полуниця",
    "sight1": "мама тато дім кіт пес сон ліс риба вода молоко м'яч лялька авто брат сестра ось мій так той вона вони "
              "але для малий великий",
    "sight2": "дуже добре тепер сьогодні вчора завтра тут куди чому багато мало завжди часто ніколи разом може треба "
              "хочу можу люблю іду бачу кажу роблю вже потім також який",
    "sight3": "адже саме справді все ніхто хтось щось ніщо кожен кілька між тому хоча замість школа друг родина діти "
              "місто ранок вечір питання відповідь історія книжка",
}
THEMES_RU = {
    "animals": "кот собака лошадь тигр зебра кролик обезьяна жираф лев медведь мышь овца коза утка лягушка сова орёл "
               "панда коала выдра верблюд бегемот змея черепаха волк лиса ёжик корова свинья заяц",
    "ocean": "волна ракушка краб кит акула коралл осьминог дельфин тюлень пляж песок риф кальмар медуза омар якорь "
             "лодка жемчуг соль остров чайка корабль маяк берег",
    "space": "звезда луна планета комета ракета орбита галактика сатурн марс венера земля юпитер астероид "
             "туманность пришелец солнце метеор кратер космонавт телескоп спутник космос",
    "food": "яблоко хлеб сыр пицца макароны суп салат банан виноград манго морковь рис мёд печенье кекс персик "
            "лимон тост масло груша слива пельмени молоко яйцо помидор блины",
    "weather": "дождь снег ветер облако буря солнце гром туман град иней радуга роса жара мороз морось торнадо "
               "молния ливень метель гололёд",
    "sports": "футбол теннис гольф хоккей регби велоспорт коньки лыжи гребля бокс карате сёрфинг шахматы плавание "
              "дзюдо бег баскетбол волейбол танцы гимнастика самбо",
    "autumn": "осень лист жёлудь каштан тыква урожай яблоко белка ёжик гриб грабли ветер шарф сапоги школа "
              "карандаш рюкзак рябина орех сова туман лужа зонтик сентябрь октябрь",
    "halloween": "тыква привидение ведьма метла кот костюм маска конфета сладости паук паутина луна сова фонарь "
                 "колпак зелье волшебник скелет монстр страх праздник ночь шляпа замок вампир",
    "winter": "снег лёд холод шарф варежка шапка куртка санки свитер иней огонь какао сапоги иглу коньки пингвин "
              "сосулька подарок звезда свеча одеяло ёлка лыжи декабрь мороз",
    "spring": "весна цветок тюльпан нарцисс ягнёнок цыплёнок гнездо яйцо зайчик дождь лужа почка пчела бабочка "
              "семена сад трава ландыш птица утёнок лягушка росток апрель скворец подснежник",
    "summer": "лето солнце пляж песок ведёрко лопатка ракушка волна плавание мороженое пикник каникулы панама очки "
              "мяч палатка лодка остров море лимонад арбуз шлёпанцы июль клубника",
    "sight1": "мама папа дом кот пёс оса лес рыба вода молоко мяч кукла сок брат сестра это нет там тот она они сам "
              "для мир сыр большой",
    "sight2": "очень хорошо теперь сегодня вчера завтра где куда почему много мало всегда часто никогда вместе может "
              "надо хочу могу люблю иду вижу говорю делаю ещё потом тоже который",
    "sight3": "ведь именно правда всё никто ничто каждый несколько между потому хотя вместо школа друг семья дети "
              "город утро вечер вопрос ответ история книга работа игра",
}
# Japanese: words in hiragana (loanwords too, as books for young children write them), one kana a square. Small
# kana are written full size in the grid (as Japanese puzzles do) but as they are in the list to find; no words with
# the long-vowel mark, which a grid can't hold
THEMES_JA = {
    "animals": "ねこ いぬ うま とら しまうま うさぎ さる きりん らいおん くま ねずみ ひつじ やぎ あひる かえる ふくろう "
               "わし ぱんだ こあら らくだ かば へび かめ おおかみ きつね たぬき しか ぞう ごりら りす",
    "ocean": "なみ かい かに くじら さめ さんご たこ いるか あざらし しお すな いか ひとで くらげ えび いかり ふね "
             "しんじゅ しま かもめ さかな わかめ はまべ うみがめ",
    "space": "ほし つき たいよう ちきゅう わくせい すいせい ぎんが かせい きんせい もくせい どせい ろけっと うちゅう "
             "いんせき あまのがわ ほしぞら ながれぼし ぼうえんきょう せいざ よぞら みかづき まんげつ",
    "food": "りんご ぱん ごはん すし うどん そば みそしる おにぎり ばなな ぶどう みかん にんじん たまご ぎゅうにゅう "
            "とまと もも いちご なし かき すいか てんぷら やきとり だんご おもち",
    "weather": "あめ ゆき かぜ くも あらし はれ かみなり きり ひょう しも にじ そよかぜ つゆ あつさ さむさ こさめ "
               "たいふう いなずま ゆうだち おおゆき",
    "sports": "やきゅう すいえい じゅうどう けんどう すもう からて たっきゅう てにす ごるふ たいそう まらそん "
              "りくじょう なわとび つなひき かけっこ ばすけっと さいくりんぐ ぼうりんぐ",
    "autumn": "あき もみじ どんぐり くり かき きのこ いちょう おちば さつまいも すすき とんぼ こおろぎ つきみ だんご "
              "いねかり しゅうかく うんどうかい りす かぜ まつたけ あかとんぼ",
    "halloween": "かぼちゃ おばけ こうもり まじょ ほうき くろねこ かそう おめん おかし くも くものす つき ふくろう "
                 "らんたん まほう がいこつ ようかい まほうつかい よる ぼうし おしろ きゅうけつき おまつり",
    "winter": "ゆき こおり てぶくろ ぼうし そり しも こたつ みかん ゆきだるま ゆきがっせん つらら おしょうがつ もち "
              "こま たこあげ かまくら ふゆやすみ おおみそか ぺんぎん だんろ ゆげ くりすます",
    "spring": "はる さくら はな たんぽぽ つくし ちょうちょ みつばち たね つぼみ にゅうがく おはなみ ひなまつり "
              "うぐいす つばめ おたまじゃくし かえる なのはな こいのぼり たけのこ いちご しんがっき はるかぜ",
    "summer": "なつ たいよう うみ すな すいか はなび まつり ゆかた かきごおり せみ あさがお ひまわり うちわ ふうりん "
              "なつやすみ かぶとむし きゃんぷ むぎわら すなはま ほたる おぼん とまと",
    # first words: one for each line of the kana table, as children learn them (あめ, かさ, さる...)
    "sight1": "あめ いぬ うし えき おに かさ きく くち けむり こま さる しか すし せみ そら たこ ちず つくえ てがみ "
              "とり なす にわ ぬの ねこ のり はな ひと ふね へや ほし まめ みみ むし もり やま ゆめ よる",
    "sight2": "あさ ひる よる きょう あした きのう おかあさん おとうさん ともだち がっこう せんせい ほん えんぴつ "
              "つくえ いす まど でんしゃ くるま じてんしゃ みち こうえん いえ なまえ うみ やま かわ そら はなび",
    "sight3": "ありがとう おはよう こんにちは こんばんは さようなら ごめんなさい いただきます ごちそうさま おやすみ "
              "いってきます ただいま おかえり よろしく がんばる たのしい うれしい かなしい おいしい おめでとう "
              "すみません だいじょうぶ まいにち いっしょに ほんとう おもしろい やさしい",
}
# Arabic: words without the article (ال), one letter a square in the grid, unjoined; the list writes them joined
THEMES_AR = {
    "animals": ("قطة كلب أسد نمر فيل زرافة قرد حصان حمار جمل بقرة خروف ماعز أرنب دب ذئب ثعلب غزال فأر سلحفاة ضفدع "
                "بطة دجاجة ديك بومة نسر حمامة عصفور ببغاء تمساح ثعبان باندا كنغر"),
    "ocean": ("بحر موجة سمكة حوت قرش دلفين أخطبوط سلطعون إسفنج صدفة مرجان رمل شاطئ قارب سفينة مرساة جزيرة لؤلؤة ميناء "
              "حبار فقمة نورس ملح شراع"),
    "space": ("شمس قمر نجمة كوكب فضاء صاروخ مجرة مذنب نيزك مريخ زحل أرض عطارد شهاب مكوك مدار تلسكوب فلك نجوم سماء "
              "ليل كسوف"),
    "food": ("خبز تفاح موز برتقال عنب تمر حليب جبن بيض أرز عسل زيتون شاي حساء سلطة دجاج سمك بطيخ ليمون تين فراولة "
             "كعك فول حمص جزر طماطم"),
    "weather": "مطر شمس غيمة ريح ثلج برد رعد برق ضباب عاصفة إعصار حرارة رطوبة نسيم مظلة غبار سحاب صقيع دفء جليد",
    "sports": ("كرة سباحة جري تنس ملعب فريق هدف حكم سباق دراجة جمباز ملاكمة كاراتيه شطرنج قفز فروسية تزلج رماية مضرب "
               "ميدالية بطولة"),
    "autumn": ("خريف ورقة شجرة رياح مطر غيوم بلوط كستناء يقطين حصاد تفاح مدرسة حقيبة دفتر قلم معطف وشاح غصن سنجاب "
               "فطر عنب رمان"),
    "halloween": ("قرع شبح خفاش ساحرة مكنسة قطة قناع حلوى عنكبوت شبكة قمر بومة ليل فانوس سحر جمجمة قلعة قبعة زي وحش "
                  "عصا ظلام"),
    "winter": ("شتاء ثلج برد جليد معطف قفاز وشاح قبعة مدفأة نار حساء مطر بطانية صقيع زلاجة سترة بطريق دب مظلة شاي "
               "كستناء"),
    "spring": ("ربيع زهرة وردة فراشة نحلة عشب شجرة برعم بذرة حديقة عصفور عش بيضة شمس مطر أرنب خضرة ياسمين توليب "
               "نسيم بستان حقل"),
    "summer": ("صيف شمس بحر شاطئ رمل سباحة بطيخ مثلجات قبعة نظارة إجازة رحلة خيمة دلو موجة صدفة حرارة نزهة مروحة "
               "عصير قارب ليمون"),
    "sight1": ("بيت باب تمر ثوب جمل حوت خبز ذهب رجل زيت سمك شمس صوت ضوء طير عين غيم قلم كلب لبن ماء نار ورد قمر بحر "
               "نهر جبل أرض فيل أسد"),
    "sight2": ("ولد بنت خالة أخت عمة جدة صديق معلم مدرسة كتاب دفتر قلم ملعب لعبة حديقة شارع سيارة طريق بحر جبل نهر "
               "مدينة قرية سوق مطبخ"),
    "sight3": ("شكرا مرحبا صباح مساء سعيد فرح جميل كبير صغير طويل قصير سريع بطيء جديد قديم نظيف قريب بعيد أحمر أزرق "
               "أخضر أصفر يوم أسبوع شهر سنة"),
}
# Hebrew: words without the article (ה), written without vowel points; the grid writes final letters in their
# usual form (שלום as שלומ), the list as written
THEMES_HE = {
    "animals": ("חתול כלב אריה נמר פיל ג׳ירפה קוף סוס חמור גמל פרה כבשה עז ארנב דוב זאב שועל צבי עכבר צב צפרדע ברווז "
                "תרנגולת ינשוף נשר יונה ציפור תוכי תנין נחש פנדה קנגורו"),
    "ocean": ("ים גל דג לווייתן כריש דולפין תמנון סרטן כוכב צדף אלמוג חול חוף סירה ספינה עוגן אי פנינה מדוזה דיונון "
              "שונית שחף מלח מפרש"),
    "space": ("שמש ירח כוכב כוכבים חלל טיל גלקסיה שביט מטאור מאדים שבתאי אדמה צדק אסטרונאוט מעבורת מסלול טלסקופ "
              "שמיים לילה ליקוי כדור"),
    "food": ("לחם תפוח בננה תפוז ענבים תמר חלב גבינה ביצה אורז דבש זית תה מרק סלט עוף דג אבטיח לימון תאנה תות עוגה "
             "פיתה חומוס גזר עגבנייה"),
    "weather": "גשם שמש ענן רוח שלג קור רעם ברק ערפל סערה קשת חום לחות בריזה מטרייה אבק עננים כפור ברד קרח",
    "sports": ("כדור שחייה ריצה טניס מגרש קבוצה שער שופט מרוץ אופניים התעמלות אגרוף קרטה שחמט קפיצה רכיבה סקי מחבט "
               "מדליה אליפות כדורגל כדורסל"),
    "autumn": ("סתיו עלה עץ רוח גשם עננים אלון ערמון דלעת אסיף תפוח כיתה תיק מחברת עיפרון מעיל צעיף ענף סנאי פטרייה "
               "רימון חצב"),
    "halloween": ("דלעת רוח עטלף מכשפה מטאטא חתול מסכה ממתק עכביש קורים ירח ינשוף לילה פנס קסם שלד טירה כובע תחפושת "
                  "שרביט חושך"),
    "winter": ("חורף שלג קור קרח מעיל כפפה צעיף כובע תנור אש מרק גשם שמיכה כפור מזחלת סוודר פינגווין דוב מטרייה תה "
               "סחלב מגפיים"),
    "spring": ("אביב פרח ורד פרפר דבורה דשא עץ ניצן זרע גינה ציפור קן ביצה שמש פריחה כלנית רקפת שקד צבעוני בריזה "
               "פרדס שדה"),
    "summer": ("קיץ שמש ים חוף חול שחייה אבטיח גלידה כובע משקפיים חופשה טיול אוהל דלי גל צדף חום פיקניק מאוורר מיץ "
               "סירה קרטיב"),
    "sight1": ("אבא אמא בית סוס כלב חתול שמש ירח לחם מים רגל דוב גמל פרח כדור ספר עיר שיר תות עוגה בובה ילד שלום אור "
               "חלב לבן פיל"),
    "sight2": ("ילד ילדה דודה אחות סבא סבתא חבר מורה כיתה ספר מחברת עיפרון שולחן כיסא משחק גינה רחוב מכונית דרך גבעה "
               "נהר עיר כפר שוק מטבח חלון"),
    "sight3": ("תודה שלום בוקר ערב שמח יפה גדול קטן ארוך קצר מהר לאט חדש ישן נקי קרוב רחוק אדום כחול ירוק צהוב יום "
               "שבוע חודש שנה ביחד"),
}
THEMES_BY_LANGUAGE = {"es": THEMES_ES, "fr": THEMES_FR, "pt": THEMES_PT, "de": THEMES_DE, "it": THEMES_IT, "nl": THEMES_NL,
                      "pl": THEMES_PL, "sv": THEMES_SV, "ja": THEMES_JA, "uk": THEMES_UK, "ru": THEMES_RU,
                      "zh": words_zh.THEMES, "ko": words_ko.THEMES, "ar": THEMES_AR, "he": THEMES_HE}
THEME_NAMES = {"animals": "Animals", "ocean": "Ocean", "space": "Space", "food": "Food", "weather": "Weather",
               "sports": "Sports", "autumn": "Autumn", "halloween": "Halloween", "winter": "Winter", "spring": "Spring",
               "summer": "Summer", "sight1": "Sight words: first", "sight2": "Sight words: next",
               "sight3": "Sight words: harder", "custom": "Your own list"}
DIRS = [(0, 1), (1, 0), (1, 1), (-1, 1), (0, -1), (-1, 0), (-1, -1), (1, -1)]   # E, S, SE, NE, then the backwards ones


def level(c):
    """Grid 8..16, 6..15 words, directions from across/down up to all eight."""
    n = 2 if c <= 3 else 4 if c <= 6 else 6 if c <= 8 else 8
    return {"size": 8 + int(math.floor((c - 1) * 8 / 9 + 0.5)), "count": 5 + c, "dirs": DIRS[:n]}


# a word as the grid has it → as it's written: Japanese full-size hiragana (きつて → きって), Hebrew letters in their
# usual form (שלומ → שלום), Arabic letters without their marks
_SHOWN = {}
WRITTEN_AS_IS = ("ja", "ar", "he")   # languages whose list shows the words as written, not as the grid has them


def shown(w):
    """A grid word as the list to find writes it: as it was written in Japanese (small kana small), Arabic (joined
    up) and Hebrew (final letters), else as it is."""
    return _SHOWN.get(w, w)


def clean_word(w):
    if i18n.LANG == "ja":   # full-size hiragana (katakana too); the list shows the word as written
        out = i18n.grid_letters(w)
        if out and i18n.kana(w) == out:
            _SHOWN[out] = w.strip()
        return out
    if i18n.LANG in WRITTEN_AS_IS:   # Arabic and Hebrew: a letter a square; the list shows the word as written
        out = i18n.grid_letters(w)
        if out and not re.search("[A-Z]", out):
            _SHOWN[out] = w.strip()
        return out
    if i18n.LANG != "en":   # accents off, the language's own letters kept (Spanish NIÑO, not NINO)
        return i18n.grid_letters(w)
    return re.sub(r"[^A-Z]", "", w.upper())   # as 2.x did (its recordings are checked)


def _alphabet():
    """The letters that fill a grid's gaps: A-Z, and Ñ in Spanish (so a word's Ñ doesn't stand out); Japanese
    hiragana."""
    if i18n.LANG == "ja":   # the 46 plain kana twice as often as those with dakuten, as in words
        return i18n.alphabet()[:46] * 2 + i18n.alphabet()[46:]
    if i18n.LANG in i18n.SQUARE_LETTERS:   # Chinese, Korean: the characters (syllables) of the language's own words
        return fill_letters()
    return i18n.grid_alphabet() if i18n.LANG in i18n.ALPHABETS else None   # (Russian grids write Ё as Е)


_FILL = {}


def fill_letters(lang=None):
    """Chinese and Korean word searches' gaps: the hanzi (or hangul syllables) of all the language's word lists, each
    as often as it comes in them, so a word's characters don't stand out among the others."""
    lang = lang or i18n.LANG
    if lang not in _FILL:
        found = i18n.SQUARE_LETTERS[lang].findall(" ".join(THEMES_BY_LANGUAGE[lang].values()))
        _FILL[lang] = "".join(found)
    return _FILL[lang]


def hidden_in(w, o):
    """A word hidden inside another (forwards or backwards) can never appear exactly once."""
    return o != w and (w in o or w[::-1] in o)


def _shuffle(items, rnd):
    for i in range(len(items) - 1, 0, -1):
        j = pick(rnd, i + 1)
        items[i], items[j] = items[j], items[i]


def word_pool(rnd, c, theme="animals", own_words=""):
    """The words for one puzzle: your own list if chosen (all of it), else a seeded pick from the theme."""
    lv = level(c)
    if theme == "custom":
        mine = list(dict.fromkeys(w for w in (clean_word(x) for x in re.split(rf"[\s{COMMAS}{SEMICOLONS}]+", own_words)) if len(w) >= 2))
        if mine:
            return mine
    themes = THEMES_BY_LANGUAGE.get(i18n.LANG, THEMES)
    pool = [w for w in (clean_word(x) for x in themes.get(theme, themes["animals"]).split(" ")) if len(w) <= lv["size"]]
    _shuffle(pool, rnd)
    chosen = []   # skip any word that hides inside (or contains) one already chosen
    for w in pool:
        if len(chosen) < lv["count"] and not any(hidden_in(w, o) or hidden_in(o, w) for o in chosen):
            chosen.append(w)
    return chosen


def find_word(grid, size, word):
    """How many places the word can be read, in any of the 8 directions (a palindrome counts once)."""
    hits, n, first = set(), len(word), word[0]
    for r in range(size):
        for c in range(size):
            if grid[r * size + c] != first:
                continue
            for dr, dc in DIRS:
                er, ec = r + dr * (n - 1), c + dc * (n - 1)
                if not (0 <= er < size and 0 <= ec < size):
                    continue
                if all(grid[(r + dr * k) * size + c + dc * k] == word[k] for k in range(1, n)):
                    a, b = r * size + c, er * size + ec
                    hits.add((min(a, b), max(a, b)))
    return len(hits)


def make_word_search(rnd, c, words):
    """{size, grid, placed, skipped}, or None if no fair fill was found (practically never)."""
    lv = level(c)
    size, dirs = lv["size"], lv["dirs"]
    left = [f"{w} (too long for {size} × {size})" for w in words if len(w) > size]
    fit = [w for w in words if len(w) <= size]
    inside = [w for w in fit if any(hidden_in(w, o) for o in fit)]
    for w in inside:
        left.append(f"{w} (it's inside {next(o for o in fit if hidden_in(w, o))})")
    # longest first; equal lengths keep their order, as JavaScript's stable sort does
    order = sorted((w for w in fit if w not in inside), key=lambda w: -len(w))
    for _attempt in range(40):
        grid, placed, skipped = [""] * (size * size), [], []
        for w in order:   # longest first; words may cross where their letters agree
            done = False
            for _t in range(300):
                dr, dc = dirs[pick(rnd, len(dirs))]
                r, col = pick(rnd, size), pick(rnd, size)
                er, ec = r + dr * (len(w) - 1), col + dc * (len(w) - 1)
                if er < 0 or ec < 0 or er >= size or ec >= size:
                    continue
                if not all(grid[(r + dr * k) * size + col + dc * k] in ("", w[k]) for k in range(len(w))):
                    continue
                for k in range(len(w)):
                    grid[(r + dr * k) * size + col + dc * k] = w[k]
                placed.append({"word": w, "r": r, "c": col, "dr": dr, "dc": dc})
                done = True
                break
            if not done:
                skipped.append(f"{w} (no room left)")
        blanks = [i for i, ch in enumerate(grid) if not ch]
        letters = _alphabet()
        for _fill in range(30):   # fill the gaps; redo the fill if it spells a listed word a second time
            for i in blanks:
                grid[i] = letters[pick(rnd, len(letters))] if letters else chr(65 + pick(rnd, 26))
            if all(find_word(grid, size, p["word"]) == 1 for p in placed):
                return {"size": size, "grid": grid, "placed": placed, "skipped": left + skipped}
    return None


def note(ws):
    """What to tell the person about words that were left out, or ""."""
    if not ws or not ws["skipped"]:
        return ""
    text = tr("Left out: {words}.").format(words=", ".join(ws["skipped"]))
    return text + (" Raise Complexity for a bigger grid." if any("too long" in t for t in ws["skipped"]) else "")


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, solve=False, **_opts):
    """The grid and the word list (or, with solve=True, the grid with each word ringed)."""
    theme = getattr(settings, "ws_theme", "animals")
    own = getattr(settings, "ws_words", "")
    ws = make_word_search(rnd, c, word_pool(rnd, c, theme, own))
    if not ws:
        return None
    size, grid, placed = ws["size"], ws["grid"], ws["placed"]
    words = sorted(p["word"] for p in placed)
    side = min(box.w, box.h) if solve else min(box.w, box.h * 0.66)
    cs = side / size
    x0 = box.x + (box.w - side) / 2
    y0 = box.y + ((box.h - side) / 2 if solve else 0)

    def centre(r, col):
        return x0 + (col + 0.5) * cs, y0 + (r + 0.5) * cs

    ctx.save()
    ctx.line_cap = ctx.line_join = "round"
    if solve:   # answer page: a hollow capsule round each word (black, then a narrower white pass)
        wide, ring = cs * 0.8, max(1, lw * 0.6)
        for white in (False, True):
            for p in placed:
                ctx.stroke_style = "#fff" if white else "#000"
                ctx.line_width = wide - 2 * ring if white else wide
                ctx.begin_path()
                ctx.move_to(*centre(p["r"], p["c"]))
                n = len(p["word"]) - 1
                ctx.line_to(*centre(p["r"] + p["dr"] * n, p["c"] + p["dc"] * n))
                ctx.stroke()
    ctx.fill_style, ctx.text_align, ctx.text_baseline = "#000", "center", "alphabetic"
    ctx.set_font(cs * 0.58, 600)
    for i in range(size * size):
        x, y = centre(i // size, i % size)
        ctx.fill_text(grid[i], x, y + cs * 0.21)
    ctx.stroke_style, ctx.line_width = "#000", max(1, lw * 0.8)
    ctx.stroke_rect(x0 - cs * 0.15, y0 - cs * 0.15, side + cs * 0.3, side + cs * 0.3)
    if not solve:   # the word list to tick off, in columns under the grid
        top = y0 + side + cs * 0.6
        avail = box.y + box.h - top
        cols = 4 if len(words) > 12 else 3
        rows = math.ceil(len(words) / cols)
        fs = min(dpi * 0.16, cs * 0.5)
        if rows * fs * 1.6 + fs * 1.8 > avail:
            fs = avail / (rows * 1.6 + 1.8)
        ctx.text_align = "left"
        ctx.set_font(fs, 700)
        ctx.fill_text(tr("Find these words"), box.x, top + fs)
        ctx.set_font(fs, 500)
        ctx.line_width = max(1, lw * 0.4)
        col_w = box.w / cols
        for i, w in enumerate(words):
            x, y = box.x + (i % cols) * col_w, top + fs * 2.7 + (i // cols) * fs * 1.6
            ctx.stroke_rect(x, y - fs * 0.78, fs * 0.8, fs * 0.8)
            ctx.fill_text(shown(w), x + fs * 1.2, y)
    ctx.restore()
    return ws
