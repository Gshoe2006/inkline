"""Vocabulary's own words (Inkline's words): 16 words for each of four steps, each with a plain meaning a child of that
age can read, in every language. Complexity picks the step (vocab.step_for): 1 at 1-3 (about ages 5-6), 2 at 4-5
(7-8), 3 at 6-7 (9-10) and 4 at 8-10 (11 and up), and a seeded few of its words.

The words are ones children meet in stories and lessons and can use in their own writing: describing words, doing
words and feeling words, not things that are named by a picture (the themes have those). Each language has its own
words for the same ideas, chosen to sit at the same step, not translated word by word. Chinese meanings end in
"| pinyin" of the word, shown for the youngest as the themes' clues are (crossword.with_pinyin).

Written as the themes are: "word: meaning" entries separated by ";".
"""

WORDS = {
    "en": {
        1: "enormous: very, very big; tiny: very, very small; delighted: very pleased; furious: very angry; "
           "exhausted: very tired; scurry: to run with quick, small steps; gobble: to eat fast; "
           "giggle: to laugh in a silly way; soggy: very wet and soft; gleaming: shiny and bright; "
           "peek: to look secretly for a moment; timid: shy and easily scared; chilly: a bit cold; "
           "tidy: neat, with things put away; grumpy: cross and in a bad mood; whisper: to speak very quietly",
        2: "curious: wanting to find out about things; ancient: very, very old; fragile: easy to break; "
           "gigantic: huge, much bigger than usual; nervous: worried about what might happen; "
           "clumsy: often bumping into or dropping things; glance: to look at something quickly; "
           "vanish: to disappear suddenly; cautious: careful to stay out of danger; drowsy: sleepy; "
           "sparkle: to shine with little flashes of light; stubborn: not willing to change your mind; "
           "generous: happy to give and share; hollow: empty inside; weary: tired out after a long time; "
           "astonished: very surprised",
        3: "reluctant: not wanting to do something; abundant: more than enough; vivid: bright and clear; "
           "persuade: to get someone to agree with you; obstacle: something in the way; "
           "fierce: wild and strong, ready to attack; anxious: worried and uneasy; "
           "magnificent: very grand and beautiful; ponder: to think about something carefully; "
           "eager: wanting very much to do something; dense: thick, with things packed close together; "
           "ascend: to go up; compassion: caring about someone who is suffering; "
           "frantic: wild with worry or hurry; resemble: to look like someone or something; "
           "scarce: hard to find, with not enough to go round",
        4: "meticulous: very careful about every detail; ambiguous: having more than one possible meaning; "
           "resilient: able to recover quickly from difficulty; eloquent: speaking or writing well and clearly; "
           "inevitable: certain to happen; diligent: hard-working and careful; "
           "benevolent: kind and wanting to help others; tranquil: calm and peaceful; "
           "elusive: hard to find or catch; candid: honest and open; obsolete: no longer used, out of date; "
           "scrutinise: to look at very closely; ominous: suggesting that something bad will happen; "
           "tenacious: refusing to give up; lethargic: slow and without energy; "
           "jubilant: full of joy, especially after a success",
    },
    "es": {
        1: "enorme: muy, muy grande; diminuto: muy, muy pequeño; contento: feliz y alegre; "
           "furioso: lleno de rabia; agotado: muy cansado; brincar: dar saltitos alegres; "
           "devorar: comer con mucha prisa; reír: hacer ja, ja, ja; empapado: muy mojado; "
           "brillante: que da mucha luz; espiar: mirar a escondidas; tímido: que siente vergüenza; "
           "fresco: un poco frío; ordenado: cada cosa en su sitio; gruñón: de mal humor todo el rato; "
           "susurrar: hablar muy bajito",
        2: "curioso: que quiere saber cosas nuevas; antiguo: muy, muy viejo; frágil: que se rompe con facilidad; "
           "inmenso: tan grande que no se le ve el final; nervioso: preocupado por lo que va a pasar; "
           "torpe: que tropieza o deja caer las cosas; ojear: mirar algo rápidamente; "
           "desaparecer: dejar de verse de repente; prudente: que tiene cuidado para evitar peligros; "
           "somnoliento: con ganas de dormir; centellear: brillar con pequeños destellos de luz; "
           "terco: que no quiere cambiar de idea; generoso: que le gusta dar y compartir; hueco: vacío por dentro; "
           "fatigado: cansado y sin fuerzas; asombrado: muy sorprendido",
        3: "reacio: que no quiere hacer algo; abundante: que hay más que suficiente; "
           "vívido: brillante y muy claro; convencer: lograr que alguien piense como tú; "
           "obstáculo: algo que impide el paso; feroz: salvaje y fuerte, listo para atacar; "
           "ansioso: inquieto y muy preocupado; magnífico: muy grandioso y hermoso; "
           "reflexionar: pensar algo con calma y atención; entusiasmado: con muchas ganas de hacer algo; "
           "denso: espeso, con las cosas muy juntas; ascender: subir; "
           "compasión: sentir pena por quien sufre y querer ayudarle; "
           "frenético: muy agitado por los nervios o la prisa; parecerse: ser casi igual a otra persona o cosa; "
           "escaso: difícil de encontrar, que no alcanza para todos",
        4: "meticuloso: muy cuidadoso con cada detalle; ambiguo: que puede entenderse de más de una manera; "
           "resiliente: capaz de recuperarse pronto de los problemas; "
           "elocuente: que habla o escribe con claridad y fuerza; inevitable: que va a pasar sí o sí; "
           "diligente: trabajador y cuidadoso; benévolo: bondadoso y con ganas de ayudar a otros; "
           "apacible: calmado y en paz; esquivo: difícil de encontrar o atrapar; franco: sincero y abierto; "
           "obsoleto: que ya no se usa, pasado de moda; escudriñar: mirar algo muy de cerca y con atención; "
           "siniestro: que hace pensar que algo malo va a ocurrir; tenaz: que no se rinde nunca; "
           "aletargado: lento y sin energía; jubiloso: lleno de alegría, sobre todo tras un éxito",
    },
    "fr": {
        1: "énorme: très, très gros; minuscule: très, très petit; ravi: très content; furieux: très en colère; "
           "épuisé: très fatigué; trottiner: courir à petits pas; dévorer: manger très vite; "
           "rigoler: rire et s'amuser; trempé: tout mouillé; brillant: qui renvoie la lumière; "
           "épier: regarder en cachette; timide: qui a peur de parler; frais: un peu froid; "
           "rangé: chaque chose à sa place; grognon: de mauvaise humeur; chuchoter: parler tout bas",
        2: "curieux: qui veut tout savoir; ancien: très, très vieux; fragile: qui se casse facilement; "
           "immense: si grand qu'on n'en voit pas le bout; nerveux: inquiet de ce qui peut arriver; "
           "maladroit: qui se cogne ou fait souvent tomber les choses; "
           "apercevoir: voir quelque chose un court instant; disparaître: ne plus être visible d'un coup; "
           "prudent: qui fait attention pour éviter le danger; somnolent: qui a envie de dormir; "
           "scintiller: briller par petits éclats de lumière; têtu: qui ne veut pas changer d'avis; "
           "généreux: qui aime donner et partager; creux: vide à l'intérieur; "
           "las: fatigué et sans plus aucune envie; stupéfait: très surpris",
        3: "réticent: qui n'a pas envie de faire quelque chose; abondant: en grande quantité, plus que suffisant; "
           "éclatant: très lumineux et plein de couleurs; persuader: amener quelqu'un à être d'accord avec toi; "
           "obstacle: ce qui bloque le passage; féroce: sauvage et fort, prêt à attaquer; "
           "anxieux: inquiet et mal à l'aise; magnifique: très grand et très beau; "
           "méditer: penser longuement et calmement à quelque chose; "
           "impatient: qui a très envie de faire quelque chose; dense: épais, avec des choses très serrées; "
           "gravir: monter en grimpant avec effort; compassion: souci sincère pour quelqu'un qui souffre; "
           "affolé: perdu à cause de la peur ou de la hâte; "
           "ressembler: avoir l'air de quelqu'un ou de quelque chose; "
           "rare: difficile à trouver, pas assez pour tout le monde",
        4: "méticuleux: très soigneux dans chaque détail; ambigu: qui peut avoir plusieurs sens; "
           "résilient: capable de se relever vite après une difficulté; "
           "éloquent: qui parle ou écrit bien et clairement; inévitable: qui arrivera forcément; "
           "consciencieux: travailleur et appliqué; bienveillant: gentil et désireux d'aider les autres; "
           "paisible: calme et serein; insaisissable: difficile à trouver ou à attraper; franc: honnête et direct; "
           "désuet: qui n'est plus utilisé, démodé; scruter: examiner de très près; "
           "menaçant: qui annonce un malheur; tenace: qui refuse d'abandonner; léthargique: lent et sans énergie; "
           "euphorique: plein de joie, surtout après une réussite",
    },
    "pt": {
        1: "enorme: muito, muito grande; minúsculo: muito, muito pequeno; contente: muito feliz; "
           "furioso: muito bravo; exausto: muito cansado; saltitar: dar pulinhos rápidos; "
           "devorar: comer bem rápido; gargalhar: rir alto e com vontade; encharcado: todo molhado; "
           "brilhante: que reflete muita luz; espiar: olhar escondido; tímido: que tem vergonha; "
           "fresco: um pouco frio; arrumado: com tudo no lugar; rabugento: de mau humor; "
           "cochichar: falar bem baixinho",
        2: "curioso: que quer descobrir coisas; antigo: muito, muito velho; frágil: que quebra com facilidade; "
           "imenso: tão grande que parece não ter fim; nervoso: preocupado com o que vai acontecer; "
           "desajeitado: que vive tropeçando ou derrubando coisas; avistar: ver algo de longe; "
           "sumir: desaparecer de repente; cauteloso: cuidadoso para evitar perigos; "
           "sonolento: com vontade de dormir; cintilar: brilhar com pequenos clarões de luz; "
           "teimoso: que não quer mudar de ideia; generoso: que gosta de dar e dividir; oco: vazio por dentro; "
           "abatido: sem forças e desanimado; espantado: muito surpreso",
        3: "relutante: que não quer fazer algo; abundante: mais do que o suficiente; "
           "vívido: brilhante e bem claro; convencer: fazer alguém concordar com você; "
           "obstáculo: algo que bloqueia o caminho; feroz: selvagem e forte, pronto para atacar; "
           "ansioso: preocupado e inquieto; magnífico: grandioso e muito bonito; "
           "refletir: pensar com calma e atenção; empolgado: com muita vontade de fazer algo; "
           "denso: espesso, com as coisas bem juntas; escalar: subir com esforço; "
           "compaixão: importar-se com quem está sofrendo; frenético: agitado demais por medo ou pressa; "
           "assemelhar-se: ter o mesmo jeito de outra pessoa ou coisa; "
           "escasso: difícil de achar, sem o bastante para todos",
        4: "meticuloso: muito cuidadoso com cada detalhe; ambíguo: que pode ter mais de um sentido; "
           "resiliente: capaz de se recuperar rápido de dificuldades; "
           "eloquente: que fala ou escreve bem e com clareza; inevitável: que com certeza vai acontecer; "
           "diligente: esforçado e cuidadoso; benevolente: bondoso e disposto a ajudar os outros; "
           "sereno: calmo e em paz; esquivo: difícil de achar ou de pegar; franco: honesto e sincero; "
           "obsoleto: que não se usa mais, ultrapassado; esquadrinhar: olhar com muita atenção, parte por parte; "
           "sinistro: que faz pensar que algo ruim vai acontecer; tenaz: que se recusa a desistir; "
           "letárgico: lento e sem energia; eufórico: cheio de alegria, sobretudo após uma vitória",
    },
    "de": {
        1: "riesig: sehr, sehr groß; winzig: sehr, sehr klein; froh: glücklich und zufrieden; "
           "wütend: sehr böse und zornig; erschöpft: sehr, sehr müde; huschen: schnell und leise laufen; "
           "mampfen: mit vollem Mund kauen; kichern: leise und albern lachen; matschig: nass und weich; "
           "glänzend: blank und hell; spähen: heimlich schauen; schüchtern: still und schnell ängstlich; "
           "kühl: ein bisschen kalt; ordentlich: alles ist aufgeräumt; mürrisch: schlecht gelaunt; "
           "flüstern: ganz leise sprechen",
        2: "neugierig: möchte gern alles herausfinden; uralt: seit sehr, sehr langer Zeit vorhanden; "
           "zerbrechlich: geht leicht kaputt; gigantisch: so groß wie ein Riese; "
           "nervös: unruhig, weil man sich Sorgen macht; tollpatschig: stößt oft an oder lässt Dinge fallen; "
           "erblicken: plötzlich etwas sehen; verschwinden: plötzlich nicht mehr da sein; "
           "vorsichtig: passt gut auf, um sich nicht wehzutun; "
           "schläfrig: möchte gern die Augen zumachen und ruhen; funkeln: in kleinen Lichtblitzen glitzern; "
           "stur: will seine Meinung nicht ändern; großzügig: gibt und teilt gern; hohl: innen leer; "
           "schlapp: müde und kraftlos; verblüfft: sehr überrascht",
        3: "widerwillig: tut etwas nur ungern; reichlich: mehr als genug; "
           "leuchtend: hell und kräftig in der Farbe; "
           "überreden: jemanden dazu bringen, das zu tun, was man möchte; Hindernis: etwas, das im Weg steht; "
           "grimmig: wütend und gefährlich aussehend; besorgt: hat Angst, dass etwas Schlimmes passiert; "
           "prächtig: sehr groß und wunderschön; grübeln: lange und genau über etwas nachdenken; "
           "eifrig: will etwas unbedingt und gern tun; dicht: eng beieinander, ohne viel Platz dazwischen; "
           "emporsteigen: in die Höhe klettern oder schweben; "
           "Mitgefühl: man versteht, wie schlecht es einem anderen geht, und will helfen; "
           "hektisch: wild vor Sorge oder Eile; ähneln: fast so aussehen wie jemand oder etwas anderes; "
           "knapp: kaum vorhanden, es reicht nicht für alle",
        4: "akribisch: achtet sehr genau auf jede Kleinigkeit; "
           "mehrdeutig: kann auf verschiedene Arten verstanden werden; "
           "widerstandsfähig: erholt sich schnell von Schwierigkeiten; "
           "redegewandt: kann gut und klar sprechen oder schreiben; unvermeidlich: wird ganz sicher passieren; "
           "gewissenhaft: fleißig und sorgfältig; wohlwollend: freundlich und bereit, anderen zu helfen; "
           "beschaulich: ruhig und friedlich; flüchtig: nur ganz kurz, schnell wieder vorbei; "
           "aufrichtig: ehrlich und ohne Hintergedanken; veraltet: nicht mehr benutzt, aus der Mode; "
           "begutachten: sehr genau prüfen und ansehen; unheilvoll: lässt ahnen, dass bald etwas Böses geschieht; "
           "beharrlich: gibt niemals auf; träge: langsam und ohne Schwung; "
           "überglücklich: voller Freude, besonders nach einem Erfolg",
    },
    "it": {
        1: "enorme: molto, molto grande; minuscolo: molto, molto piccolo; contento: felice e soddisfatto; "
           "furioso: molto arrabbiato; sfinito: stanchissimo; trotterellare: correre a piccoli passi; "
           "divorare: mangiare in fretta; ridacchiare: fare hi hi hi, divertito; fradicio: tutto bagnato e molle; "
           "luccicante: lucido e brillante; sbirciare: guardare di nascosto; timido: si vergogna e ha paura; "
           "fresco: un po' freddo; ordinato: ogni cosa al suo posto; brontolone: sempre di cattivo umore; "
           "sussurrare: parlare pianissimo",
        2: "curioso: vuole scoprire tante cose; antico: molto, molto vecchio; fragile: si rompe facilmente; "
           "colossale: grande come un gigante; nervoso: preoccupato per quello che può succedere; "
           "goffo: urta spesso le cose o le fa cadere; intravedere: notare qualcosa solo per un attimo; "
           "svanire: sparire all'improvviso; prudente: attento a evitare i pericoli; "
           "assonnato: ha tanta voglia di dormire; scintillare: brillare con piccoli lampi di luce; "
           "testardo: non vuole mai cambiare idea; generoso: felice di dare e condividere; cavo: vuoto dentro; "
           "affaticato: stanco e senza forze; stupefatto: molto sorpreso",
        3: "riluttante: non ha voglia di fare qualcosa; abbondante: più che sufficiente; "
           "vivace: luminoso e pieno di colore; convincere: far sì che qualcuno sia d'accordo con te; "
           "ostacolo: qualcosa che blocca il passaggio; feroce: selvaggio e forte, pronto ad attaccare; "
           "ansioso: preoccupato e inquieto; magnifico: molto grandioso e bello; "
           "riflettere: pensare con attenzione a qualcosa; desideroso: che vuole moltissimo fare qualcosa; "
           "fitto: con le cose molto vicine tra loro; arrampicarsi: salire aggrappandosi con mani e piedi; "
           "compassione: dispiacere per chi soffre, con voglia di aiutarlo; "
           "frenetico: agitato per la fretta o la paura; "
           "somigliare: avere un aspetto quasi uguale a qualcun altro; "
           "scarso: difficile da trovare, non basta per tutti",
        4: "meticoloso: attentissimo a ogni dettaglio; ambiguo: si può capire in più di un modo; "
           "resiliente: si riprende in fretta dalle difficoltà; eloquente: parla o scrive bene e in modo chiaro; "
           "inevitabile: succederà di sicuro; diligente: lavora con impegno e cura; "
           "benevolo: gentile e pronto ad aiutare gli altri; placido: calmo e pacifico; "
           "sfuggente: difficile da trovare o da afferrare; schietto: sincero e diretto; "
           "obsoleto: non più usato, superato; scrutare: osservare molto da vicino; "
           "minaccioso: fa pensare che stia per succedere qualcosa di brutto; tenace: non si arrende mai; "
           "letargico: lento e senza energia; esultante: pieno di gioia, soprattutto dopo un successo",
    },
    "nl": {
        1: "reusachtig: heel erg groot; piepklein: niet groter dan een mier; blij: vrolijk en tevreden; "
           "woedend: heel erg boos; uitgeput: heel erg moe; trippelen: met snelle pasjes lopen; "
           "schrokken: heel snel eten; giechelen: zacht en gek lachen; doorweekt: helemaal nat en zacht; "
           "glimmend: blinkend en helder; gluren: stiekem kijken; verlegen: stil en snel bang; "
           "fris: een beetje koud; netjes: alles is opgeruimd; chagrijnig: slecht gehumeurd; "
           "fluisteren: heel zacht praten",
        2: "nieuwsgierig: wil graag dingen te weten komen; eeuwenoud: heel, heel lang geleden gemaakt; "
           "breekbaar: gaat snel kapot; gigantisch: zo groot als een reus; "
           "zenuwachtig: bang voor wat er kan gebeuren; onhandig: stoot vaak ergens tegen of laat dingen vallen; "
           "speuren: zoeken door heel goed te kijken; verdwijnen: ineens weg zijn; "
           "voorzichtig: goed oppassen voor gevaar; slaperig: wil graag gaan liggen en de ogen dichtdoen; "
           "fonkelen: schitteren met kleine lichtflitsjes; koppig: wil niet van mening veranderen; "
           "gul: geeft en deelt graag; hol: leeg vanbinnen; afgemat: moe en zonder kracht; "
           "verbaasd: heel erg verrast",
        3: "onwillig: doet iets niet graag; overvloedig: meer dan genoeg; "
           "levendig: helder en duidelijk, vol kleur; overhalen: iemand zover krijgen dat hij het met je eens is; "
           "obstakel: iets wat in de weg staat; woest: wild en sterk, klaar om aan te vallen; "
           "ongerust: bang dat er iets mis is; indrukwekkend: zo groots en mooi dat je er stil van wordt; "
           "piekeren: lang en diep nadenken over iets; gretig: heel graag iets willen doen; "
           "dicht: met dingen vlak tegen elkaar aan; beklimmen: naar boven gaan; "
           "medeleven: zorg voor iemand die het moeilijk heeft; paniekerig: wild van zorgen of haast; "
           "aarzelen: niet goed durven kiezen of beginnen; "
           "schaars: moeilijk te vinden, er is niet genoeg voor iedereen",
        4: "nauwgezet: let heel goed op elk detail; dubbelzinnig: kan op meer dan één manier begrepen worden; "
           "veerkrachtig: herstelt snel na tegenslag; welsprekend: kan zich goed en helder uitdrukken in woorden; "
           "onvermijdelijk: gebeurt zeker; ijverig: hardwerkend en zorgvuldig; "
           "welwillend: vriendelijk en bereid anderen te helpen; sereen: kalm en vredig; "
           "ongrijpbaar: moeilijk te vinden of te vangen; openhartig: eerlijk, zegt gewoon wat hij denkt; "
           "achterhaald: niet meer gebruikt, ouderwets; inspecteren: heel nauwkeurig bekijken; "
           "onheilspellend: doet vermoeden dat er iets ergs gaat gebeuren; vasthoudend: geeft nooit op; "
           "lusteloos: traag en zonder energie; jubelend: vol vreugde, vooral na een succes",
    },
    "pl": {
        1: "ogromny: bardzo, bardzo duży; malutki: bardzo, bardzo drobny; zachwycony: bardzo zadowolony; "
           "wściekły: bardzo zły; wyczerpany: bardzo, bardzo zmęczony; dreptać: chodzić drobnymi kroczkami; "
           "pałaszować: jeść szybko i ze smakiem; chichotać: śmiać się cichutko; przemoczony: cały mokry; "
           "lśniący: błyszczący i jasny; zaglądać: patrzeć do środka; nieśmiały: wstydzi się innych; "
           "chłodny: trochę zimny; schludny: czysty i zadbany; naburmuszony: obrażony i w złym humorze; "
           "szeptać: mówić bardzo cicho",
        2: "ciekawski: taki, który chce wszystko wiedzieć; starożytny: z bardzo dawnych czasów; "
           "kruchy: łatwo się łamie lub tłucze; olbrzymi: tak wielki, że trudno go objąć wzrokiem; "
           "zdenerwowany: martwi się, co się zaraz stanie; niezdarny: często się potyka i coś upuszcza; "
           "zerknąć: szybko na coś spojrzeć; zniknąć: nagle przestać być widocznym; "
           "ostrożny: uważa, żeby nic złego się nie stało; senny: chce mu się spać; "
           "migotać: świecić słabym, drżącym światłem; uparty: nie chce zmienić zdania; "
           "hojny: chętnie daje i dzieli się z innymi; wydrążony: pusty w środku; "
           "znużony: zmęczony czymś, co długo trwa; zdumiony: bardzo zdziwiony",
        3: "niechętny: nie ma ochoty czegoś robić; obfity: taki, że jest go więcej, niż trzeba; "
           "jaskrawy: bardzo mocny i rzucający się w oczy (o kolorze); "
           "przekonywać: sprawiać, że ktoś się z tobą zgodzi; przeszkoda: coś, co stoi na drodze; "
           "drapieżny: dziki, silny i gotowy zaatakować; zatroskany: pełen zmartwień i obaw; "
           "majestatyczny: wielki, dostojny i zachwycająco piękny; "
           "rozmyślać: długo i spokojnie się nad czymś zastanawiać; "
           "zapalony: bardzo czegoś chce i cieszy się na to; "
           "gęsty: taki, w którym wszystko jest ciasno, blisko siebie; wznosić się: iść albo lecieć w górę; "
           "współczucie: troska o kogoś, kto cierpi; gorączkowy: pełen pośpiechu i niepokoju; "
           "przypominać: być podobnym do kogoś lub czegoś; rzadki: trudny do znalezienia, bo jest go mało",
        4: "skrupulatny: bardzo dokładny w każdym szczególe; "
           "dwuznaczny: można go rozumieć na więcej niż jeden sposób; "
           "odporny: szybko wraca do siebie po trudnościach; elokwentny: mówi lub pisze pięknie i jasno; "
           "nieunikniony: taki, który na pewno się wydarzy; sumienny: pracowity i staranny; "
           "wielkoduszny: szlachetny, dobry i wyrozumiały dla innych; błogi: cichy, spokojny i bardzo przyjemny; "
           "nieuchwytny: trudny do znalezienia lub złapania; prostolinijny: uczciwy, mówi bez kręcenia, co myśli; "
           "przestarzały: już nieużywany, niemodny; analizować: bardzo dokładnie coś badać, część po części; "
           "złowieszczy: zapowiada nieszczęście lub kłopoty; nieustępliwy: nie poddaje się ani nie rezygnuje; "
           "ospały: powolny i bez energii; rozradowany: pełen szczęścia, zwłaszcza po sukcesie",
    },
    "sv": {
        1: "enorm: väldigt, väldigt stor; pytteliten: inte större än en myra; förtjust: väldigt glad; "
           "rasande: väldigt arg; utmattad: väldigt trött; kila: springa med snabba, små steg; "
           "glufsa: äta fort och mycket; fnissa: skratta på ett fånigt sätt; sörjig: blöt och mjuk; "
           "glänsande: blank och skinande; kika: titta snabbt; blyg: lite rädd och tyst bland andra; "
           "kylig: lite kall; prydlig: snygg, allt på sin plats; grinig: sur och på dåligt humör; "
           "viska: prata väldigt tyst",
        2: "nyfiken: vill ta reda på saker; uråldrig: väldigt, väldigt gammal; ömtålig: går lätt sönder; "
           "gigantisk: stor som en jätte; nervös: orolig för vad som kan hända; "
           "klumpig: tappar och stöter ofta i saker; snegla: titta snabbt och lite i smyg; "
           "försvinna: plötsligt inte synas längre; försiktig: aktar sig för fara; dåsig: sömnig; "
           "glittra: blänka med små ljusblixtar; envis: vill inte ändra sig; "
           "generös: gillar att ge och dela med sig; ihålig: tom inuti; "
           "orkeslös: trött och utan kraft efter lång tid; häpen: väldigt förvånad",
        3: "motvillig: gör något fast man inte har lust; riklig: mer än tillräckligt; "
           "intensiv: stark och klar, syns tydligt; övertala: få någon att hålla med dig; "
           "hinder: något som är i vägen; vildsint: ilsken och stark, redo att anfalla; "
           "ängslig: orolig och osäker; storslagen: väldigt pampig och vacker; "
           "grubbla: tänka länge och noga på något; ivrig: vill väldigt gärna göra något; "
           "tät: med saker som sitter nära varandra; stiga: röra sig uppåt, högre och högre; "
           "medkänsla: att bry sig om någon som lider; uppjagad: vild av oro eller stress; "
           "likna: se ut som någon eller något; sällsynt: svår att hitta, det finns inte mycket",
        4: "minutiös: mycket noga med varje detalj; tvetydig: kan betyda mer än en sak; "
           "motståndskraftig: kommer snabbt igen efter svårigheter; "
           "vältalig: uttrycker sig klart och vackert i ord; oundviklig: kommer säkert att hända; "
           "plikttrogen: sköter sina uppgifter noga och ansvarsfullt; välvillig: snäll och hjälper gärna andra; "
           "fridfull: lugn och stilla; gäckande: svår att få tag på eller förstå; uppriktig: ärlig och öppen; "
           "föråldrad: används inte längre, omodern; granska: titta mycket noga på något; "
           "olycksbådande: varslar om att något dåligt ska hända; ihärdig: ger aldrig upp; "
           "håglös: långsam och utan energi; jublande: full av glädje, särskilt efter en seger",
    },
    "ru": {
        1: "огромный: очень-очень большой; крошечный: очень-очень маленький; счастливый: очень радостный; "
           "сердитый: очень злой; уставший: тот, у кого нет сил; семенить: идти мелкими шажками; "
           "уплетать: есть быстро и с аппетитом; хихикать: смеяться тихо и глуповато; "
           "промокший: облитый водой насквозь; блестящий: яркий и сверкающий; подглядывать: смотреть тайком; "
           "робкий: стеснительный и пугливый; прохладный: немного холодный; аккуратный: чистый, всё на месте; "
           "ворчливый: недовольный, всё бурчит; шептать: говорить очень тихо",
        2: "любопытный: хочет всё узнать; древний: очень-очень старый; хрупкий: легко ломается и бьётся; "
           "гигантский: огромный, как великан; взволнованный: беспокоится о том, что может случиться; "
           "неуклюжий: часто всё роняет и задевает; взглянуть: быстро посмотреть; "
           "исчезнуть: вдруг пропасть из виду; осторожный: бережётся от опасности; сонный: хочет спать; "
           "сверкать: блестеть яркими искорками; упрямый: не хочет менять своё мнение; "
           "щедрый: любит дарить и делиться; полый: пустой внутри; утомлённый: уставший после долгого труда; "
           "изумлённый: очень удивлённый",
        3: "нехотя: без желания, через силу; обильный: больше, чем нужно; красочный: яркий и живой; "
           "убеждать: добиваться, чтобы кто-то согласился с тобой; препятствие: то, что мешает пройти; "
           "свирепый: дикий и сильный, готов напасть; тревожный: полный беспокойства и страха; "
           "величественный: огромный, торжественный и красивый; размышлять: долго и внимательно обдумывать; "
           "жаждать: очень сильно чего-то хотеть; густой: плотный, всё растёт близко друг к другу; "
           "подниматься: двигаться вверх; сострадание: жалость и забота о том, кому плохо; "
           "лихорадочный: очень торопливый и беспокойный; напоминать: быть похожим на кого-то или что-то; "
           "скудный: такой, что всего мало и не хватает",
        4: "скрупулёзный: очень внимательный к каждой мелочи; двусмысленный: можно понять по-разному; "
           "стойкий: справляется с трудностями и не ломается; "
           "красноречивый: говорит или пишет ясно, ярко и убедительно; "
           "неизбежный: такой, что обязательно случится; усердный: трудолюбивый и старательный; "
           "великодушный: добрый, готовый помочь и простить; безмятежный: спокойный и мирный; "
           "неуловимый: такой, которого трудно найти или поймать; искренний: честный, говорит то, что думает; "
           "устаревший: больше не используется, вышел из моды; исследовать: изучать очень внимательно и подробно; "
           "зловещий: предвещает что-то плохое; упорный: никогда не сдаётся; вялый: медленный и без сил; "
           "ликующий: полный радости, особенно после успеха",
    },
    "uk": {
        1: "величезний: дуже-дуже великий; крихітний: дуже-дуже малий; радісний: дуже веселий і щасливий; "
           "сердитий: дуже злий; втомлений: який хоче відпочити; дріботіти: бігти малими кроками; "
           "уминати: їсти швидко й багато; хихотіти: сміятися тихенько; розмоклий: мокрий і м’який; "
           "блискучий: який сяє і світить; зазирнути: потай глянути на мить; боязкий: який усього лякається; "
           "змерзлий: якому стало холодно; охайний: чистий, усе на місці; "
           "буркотливий: невдоволений, у поганому настрої; шепотіти: говорити дуже тихо",
        2: "допитливий: який хоче все дізнатися; давній: дуже-дуже старий; крихкий: який легко зламати; "
           "гігантський: набагато більший, ніж звичайно; схвильований: який тривожиться перед чимось; "
           "незграбний: який часто спотикається і все впускає; зиркнути: кинути короткий погляд; "
           "зникнути: раптом стати невидимим; обережний: який уникає небезпеки; сонний: який хоче спати; "
           "іскритися: сяяти маленькими вогниками; упертий: який не хоче змінювати думку; "
           "щедрий: який радо дає і ділиться; порожнистий: пустий усередині; "
           "знесилений: який дуже втомився після довгої праці; здивований: вражений чимось несподіваним",
        3: "вагатися: не наважуватися щось зробити; рясний: якого дуже багато, більше ніж треба; "
           "яскравий: світлий, чіткий і барвистий; переконати: зробити так, щоб інший погодився з тобою; "
           "перешкода: те, що заважає пройти чи щось зробити; лютий: дикий і сильний, готовий напасти; "
           "тривожний: неспокійний і занепокоєний; розкішний: дуже багатий, пишний і гарний; "
           "розмірковувати: довго й уважно думати про щось; охочий: готовий радо взятися до справи; "
           "густий: щільний, де все близько одне до одного; підніматися: рухатися вгору; "
           "співчуття: жаль до того, кому боляче чи погано; несамовитий: шалений від страху чи поспіху; "
           "скидатися: бути схожим на когось чи щось; рідкісний: якого важко знайти, бо його мало",
        4: "ретельний: дуже уважний до кожної дрібниці; двозначний: який можна зрозуміти по-різному; "
           "незламний: який не здається і швидко оговтується після труднощів; "
           "красномовний: який гарно й переконливо говорить чи пише; неминучий: такий, що обов’язково станеться; "
           "сумлінний: який чесно й старанно виконує свою роботу; "
           "доброзичливий: привітний і завжди готовий допомогти іншим; умиротворений: тихий і спокійний; "
           "невловимий: якого важко знайти чи спіймати; щирий: чесний і відкритий; "
           "застарілий: який уже не вживають, вийшов з ужитку; "
           "аналізувати: уважно вивчати щось частину за частиною; зловісний: який віщує щось погане; "
           "наполегливий: який ніколи не здається; млявий: повільний і без сил; "
           "ликувати: бурхливо радіти, особливо після успіху",
    },
    "ja": {
        1: "でっかい: とても おおきい; ちっちゃい: とても ちいさい; よろこぶ: うれしい きもちに なる; おこる: ぷんぷん はらを たてる; くたくた: とても つかれた ようす; "
           "ちょこちょこ: こまかく いそいで あるく; ぱくぱく: いそいで たべる ようす; くすくす: こっそり わらう ようす; びしょびしょ: とても ぬれて いる; ぴかぴか: ひかって きれい; "
           "のぞく: すきまから そっと みる; おくびょう: すぐ こわがる こと; ひんやり: すこし つめたい かんじ; きちんと: ちらかって いない ようす; ふきげん: きげんが わるい こと; "
           "ささやく: ちいさな こえで はなす",
        2: "きょうみしんしん: もっと知りたくて たまらない ようす; 大むかし: ずっとずっと前のころ; もろい: すぐにわれたり、くずれたりする; きょだい: 見上げるほど 大きいこと; "
           "きんちょうする: しんぱいで 体がかたくなる; そそっかしい: おちつきがなく、よく ぶつかったり おとしたりする; ちらりと見る: ほんの すこしだけ 目を むける; "
           "すがたをけす: きゅうに 見えなくなる; ようじんぶかい: きけんに あわないよう 気をつける; うとうと: ねむくて 目がとじそうな ようす; きらきらする: 小さな光が たくさん かがやく; "
           "がんこ: 自分の考えを かえないこと; 気前がいい: よろこんで 人にあげたり 分けたりする; からっぽ: 中に なにも 入っていない; へとへと: もう うごけないほど つかれた; "
           "びっくりする: とても おどろく",
        3: "しぶしぶ: 気が進まないまま、いやいやするようす; 豊富: 十分すぎるほど たくさんあること; あざやか: 色や形がはっきりして美しいようす; 説得する: 話をして 相手になっとくしてもらう; "
           "障害: 物事を進めるのをじゃまするもの; どうもう: 性質があらく、おそいかかりそうなようす; 不安: 心配で落ち着かない気持ち; 見事: とてもすばらしく、りっぱなこと; "
           "考えこむ: 一つのことを ずっと深く思う; 意気ごむ: ぜひやりとげようと、はりきる; 生いしげる: 草や木が すきまなくのびる; よじのぼる: 手足を使って高い所へ上がる; "
           "思いやり: 相手の気持ちを考えて、やさしくすること; うろたえる: どうしていいかわからず、あわてる; 似通う: 形や様子が近く、ちがいが少ない; とぼしい: 少ししかなく、足りないようす",
        4: "念入り: 細部まで注意を行きとどかせること; あいまい: どちらの意味にもとれて、はっきりしない; 打たれ強い: つらいことがあっても、すぐ元気を取りもどす; 能弁: 話がうまく、すらすらと語れること; "
           "必然: どうしてもそうなると決まっていること; 勤勉: まじめに、こつこつ働くこと; 情け深い: 人を思いやり、助けようとする心がある; のどか: 静かで のんびりしているようす; "
           "とらえどころがない: つかまえにくく、正体がわかりにくい; 率直: かくさず、ありのままに言うこと; 時代おくれ: 今ではもう古くて使われないこと; "
           "目をこらす: じっと見つめて、細かい所まで見ようとする; ふきつ: 悪いことが起こりそうな感じがすること; ねばり強い: 最後まであきらめずにがんばる; 無気力: やる気がなく、ぼんやりしているようす; "
           "有頂天: うれしさのあまり、むちゅうになるようす",
    },
    "ko": {
        1: "커다랗다: 아주아주 크다; 조그맣다: 아주아주 작다; 기쁘다: 마음이 아주 좋다; 화나다: 기분이 나빠 성이 나다; 지치다: 힘이 다 빠지다; 종종거리다: 작은 걸음으로 빨리 걷다; "
           "꿀꺽: 한 번에 삼키는 모양; 키득거리다: 참으며 몰래 웃다; 축축하다: 물기가 있어 젖어 있다; 눈부시다: 빛이 너무 밝다; 엿보다: 몰래 살짝 살피다; "
           "수줍다: 남 앞에서 부끄러워하다; 쌀쌀하다: 조금 춥다; 깔끔하다: 깨끗하고 가지런하다; 뾰로통하다: 화가 나서 입을 내밀다; 속삭이다: 아주 작게 말하다",
        2: "궁금하다: 무엇인지 알고 싶어 마음이 쓰이다; 까마득하다: 시간이 아주 멀고 오래되다; 여리다: 약해서 쉽게 다치거나 망가지다; 거대하다: 엄청나게 크다; "
           "조마조마하다: 일이 잘못될까 봐 마음이 불안하다; 덜렁대다: 침착하지 못해 자주 부딪치거나 떨어뜨리다; 힐끔거리다: 남이 모르게 자꾸 슬쩍 쳐다보다; "
           "사라지다: 갑자기 눈앞에서 없어지다; 조심스럽다: 다치지 않게 잘 살피며 행동하다; 나른하다: 힘이 없고 졸음이 오다; 반짝이다: 작은 빛이 잠깐씩 빛나다; "
           "고집스럽다: 자기 생각을 잘 바꾸지 않다; 베풀다: 남에게 기꺼이 나누어 주다; 텅 비다: 속에 아무것도 없다; 녹초가 되다: 기운이 다 빠져 몸이 축 늘어지다; "
           "깜짝 놀라다: 뜻밖의 일에 가슴이 철렁하다",
        3: "마지못하다: 하기 싫지만 어쩔 수 없이 하다; 풍부하다: 넉넉하고 아주 많다; 선명하다: 색이나 모양이 뚜렷하고 또렷하다; 설득하다: 잘 말해서 상대가 내 뜻을 따르게 하다; "
           "장애물: 앞길을 가로막는 것; 사납다: 성질이 거칠고 무섭다; 불안하다: 걱정되어 마음이 편하지 않다; 웅장하다: 크고 멋져서 우러러보이다; "
           "곱씹다: 어떤 일을 되풀이하여 깊이 생각하다; 간절하다: 몹시 바라고 원하다; 빽빽하다: 사이가 좁게 촘촘히 들어차 있다; 상승하다: 위쪽으로 올라가다; "
           "동정심: 남의 어려움을 함께 슬퍼하는 마음; 허둥대다: 마음이 급해 어쩔 줄 모르고 서두르다; 흡사하다: 거의 같아 보일 만큼 비슷하다; 드물다: 흔하지 않고 아주 적다",
        4: "치밀하다: 아주 자세하고 빈틈이 없다; 모호하다: 뜻이 분명하지 않아 여러 가지로 해석되다; 회복력: 어려움을 겪어도 빨리 다시 일어서는 힘; "
           "유창하다: 말이나 글이 막힘없이 매끄럽다; 불가피하다: 피할 방법이 없다; 근면하다: 부지런히 열심히 일하다; 자비롭다: 남을 불쌍히 여기고 돕고자 하다; "
           "평온하다: 걱정 없이 조용하고 편안하다; 종잡을 수 없다: 짐작하거나 붙잡기 어렵다; 솔직하다: 숨김없이 바르고 정직하다; 구식: 낡아서 이제는 쓰지 않는 옛 방식; "
           "검토하다: 내용을 하나하나 자세히 따져 보다; 불길하다: 나쁜 일이 생길 것 같은 느낌이 들다; 끈질기다: 쉽게 포기하지 않고 끝까지 버티다; "
           "무기력하다: 힘이 없고 아무것도 하기 싫다; 의기양양하다: 일을 이루어 뽐내며 기뻐하다",
    },
    "zh": {
        1: "巨大: 非常非常大 | jù dà; 小小: 非常非常小 | xiǎo xiǎo; 开心: 心里很高兴 | kāi xīn; 气呼呼: 很生气的样子 | qì hū hū; "
           "累坏了: 一点力气也没有了 | lèi huài le; 蹦蹦跳跳: 一边跑一边跳 | bèng bèng tiào tiào; 大口大口: 一口接一口吃得很快 | dà kǒu dà kǒu; "
           "笑嘻嘻: 满脸开心的样子 | xiào xī xī; 湿透: 全身都是水 | shī tòu; 亮晶晶: 闪着光，很好看 | liàng jīng jīng; 偷看: 悄悄地瞧一下 | tōu kàn; "
           "胆小: 很容易害怕 | dǎn xiǎo; 凉凉: 有一点点冷 | liáng liáng; 整齐: 东西摆放得好好的 | zhěng qí; 闷闷不乐: 心里不痛快 | mèn mèn bù lè; "
           "悄悄说: 很轻很轻地讲 | qiāo qiāo shuō",
        2: "好奇: 什么都想知道 | hào qí; 古老: 经历了很多很多年 | gǔ lǎo; 易碎: 一碰就会破 | yì suì; 庞大: 大得像巨人一样 | páng dà; "
           "紧张: 担心会发生什么，心里不安 | jǐn zhāng; 笨手笨脚: 常常碰到或弄掉东西 | bèn shǒu bèn jiǎo; 张望: 向四周看来看去 | zhāng wàng; "
           "消失: 一下子不见了 | xiāo shī; 小心: 注意别出危险 | xiǎo xīn; 迷迷糊糊: 想睡觉，睁不开眼 | mí mí hū hū; "
           "闪闪发光: 像星星一样一下一下地亮 | shǎn shǎn fā guāng; 固执: 不肯改变自己的想法 | gù zhí; 大方: 乐意把东西送给别人，和别人分享 | dà fang; "
           "空心: 里面什么也没有 | kōng xīn; 疲倦: 非常累，没有精神 | pí juàn; 吃惊: 感到非常意外 | chī jīng",
        3: "不情愿: 心里不想去做 | bù qíng yuàn; 丰富: 种类多，数量足 | fēng fù; 鲜明: 清楚明亮，一眼就能看出 | xiān míng; "
           "说服: 让别人同意自己的看法 | shuō fú; 障碍: 挡在路上的东西 | zhàng ài; 凶猛: 又野又强，随时会扑上来 | xiōng měng; 焦虑: 担心得坐立不安 | jiāo lǜ; "
           "壮丽: 宏大而美得让人惊叹 | zhuàng lì; 沉思: 安静地认真想事情 | chén sī; 渴望: 非常非常想要 | kě wàng; 茂密: 草木长得又多又挤 | mào mì; "
           "攀登: 抓着往高处爬 | pān dēng; 同情: 为别人的痛苦而难过 | tóng qíng; 手忙脚乱: 急得不知道先做什么 | shǒu máng jiǎo luàn; "
           "相似: 看起来差不多 | xiāng sì; 稀少: 很少，不容易找到 | xī shǎo",
        4: "一丝不苟: 每个细节都非常认真 | yī sī bù gǒu; 模棱两可: 怎么理解都行，意思不明确 | mó léng liǎng kě; 坚韧: 遇到困难也能很快振作起来 | jiān rèn; "
           "能言善辩: 说话清楚又有说服力 | néng yán shàn biàn; 不可避免: 一定会发生，躲不开 | bù kě bì miǎn; 勤奋: 努力又认真 | qín fèn; "
           "仁慈: 善良，乐于帮助别人 | rén cí; 宁静: 没有吵闹，平和安稳 | níng jìng; 难以捉摸: 很难找到或抓住 | nán yǐ zhuō mō; "
           "坦率: 说话直接，诚实不隐瞒 | tǎn shuài; 过时: 老旧了，现在已经没人用 | guò shí; 审视: 非常认真地察看 | shěn shì; "
           "不祥: 好像预示着坏事要发生 | bù xiáng; 坚持不懈: 无论多难都不放弃 | jiān chí bù xiè; 无精打采: 没有力气，提不起劲 | wú jīng dǎ cǎi; "
           "欢欣鼓舞: 因成功而高兴得不得了 | huān xīn gǔ wǔ",
    },
    "ar": {
        1: "ضخم: كبير جدا; ضئيل: صغير جدا; مسرور: سعيد جدا; غاضب: منزعج جدا; متعب: يحتاج إلى الراحة; "
           "هرول: مشى بسرعة; التهم: أكل بسرعة كبيرة; قهقه: ضحك بصوت مرتفع; مبلل: فيه ماء كثير فصار طريا; "
           "لامع: يبرق ويضيء; تلصص: نظر خفية لحظة; خجول: يستحي ويخاف بسهولة; بارد: ليس دافئا; "
           "مرتب: كل شيء في مكانه; عابس: وجهه متضايق وغير راض; همس: تكلم بصوت منخفض جدا",
        2: "فضولي: يحب أن يعرف كل شيء; عتيق: قديم جدا جدا; هش: ينكسر بسهولة; عملاق: أكبر بكثير من المعتاد; "
           "قلق: خائف مما قد يحدث; أخرق: يتعثر ويوقع الأشياء كثيرا; رمق: نظر نظرة سريعة; "
           "اختفى: ذهب فجأة فلم نعد نراه; حذر: يبتعد عن الخطر; نعسان: يريد أن ينام; "
           "تلألأ: لمع بومضات صغيرة من الضوء; عنيد: لا يغير رأيه أبدا; كريم: يحب العطاء والمشاركة; "
           "أجوف: فارغ من الداخل; منهك: متعب بعد جهد طويل; مندهش: متفاجئ كثيرا",
        3: "متردد: غير راغب في فعل شيء; وفير: أكثر من الحاجة; ساطع: مشرق وواضح جدا; أقنع: جعل غيره يوافق على رأيه; "
           "عقبة: شيء يقف في الطريق ويمنع التقدم; شرس: قوي ومتوحش ومستعد للهجوم; متوتر: مضطرب وغير مرتاح; "
           "فخم: عظيم وجميل جدا; تأمل: فكر في شيء بهدوء وعمق; متلهف: يريد شيئا بشدة; "
           "كثيف: أشياؤه متقاربة ومتلاصقة; ارتقى: صعد إلى أعلى; تعاطف: إحساس بألم من يعاني ورغبة في مساعدته; "
           "مذعور: خائف ومضطرب بشدة; شابه: كان مثل غيره في الشكل; نادر: صعب أن تجده لأنه قليل",
        4: "مدقق: يراجع كل تفصيل بعناية; ملتبس: يمكن فهمه بأكثر من طريقة; صامد: يتحمل الصعاب ويعود قويا بسرعة; "
           "فصيح: يتكلم ويكتب بوضوح وجمال; حتمي: لا بد أن يحدث; مجتهد: يعمل بجد وعناية; "
           "محسن: يفعل الخير ويساعد الناس; وادع: ساكن ومطمئن; مراوغ: يصعب الإمساك به أو العثور عليه; "
           "صريح: صادق وواضح في كلامه; متقادم: لم يعد مستعملا، تجاوزه الزمن; "
           "تفحص: نظر إلى الشيء عن قرب وبعناية شديدة; مشؤوم: ينذر بحدوث شيء سيئ; مثابر: لا يستسلم أبدا; "
           "خامل: بطيء وبلا نشاط; مبتهج: مملوء بالفرح، خاصة بعد نجاح",
    },
    "he": {
        1: "ענק: גדול מאוד מאוד; זעיר: קטן מאוד מאוד; מאושר: שמח מאוד; זועם: כועס מאוד; עייף: צריך מנוחה ושינה; "
           "לדהור: לרוץ מהר מאוד; לזלול: לאכול מהר והרבה; לצחקק: להשמיע קולות שמחה קטנים; רטוב: יש עליו מים; "
           "מבריק: נוצץ וזוהר; להציץ: להסתכל בסתר לרגע; ביישן: שקט ונבהל בקלות; קריר: לא חם, אבל לא קפוא; "
           "מסודר: כל דבר במקומו; נרגן: במצב רוח רע ומתלונן; ללחוש: לדבר בשקט מאוד",
        2: "סקרן: רוצה לגלות דברים חדשים; עתיק: ישן מאוד מאוד; שביר: קל לנפץ אותו; עצום: גדול הרבה יותר מהרגיל; "
           "מודאג: חושש ממה שעלול לקרות; מגושם: נתקל בדברים ומפיל אותם; להעיף מבט: להסתכל על משהו לרגע קצר; "
           "להיעלם: לפתע לא להיראות יותר; זהיר: נשמר מסכנה; מנומנם: רוצה לישון; "
           "לנצנץ: לזרוח בהבהובים קטנים של אור; עקשן: לא מוכן לשנות את דעתו; נדיב: אוהב לתת ולחלוק; "
           "חלול: ריק מבפנים; מותש: עייף מאוד אחרי מאמץ ארוך; נדהם: מופתע מאוד",
        3: "מהסס: לא בטוח אם לעשות משהו; שופע: יש בו יותר ממה שצריך; ססגוני: צבעוני, בהיר וחי; "
           "לשכנע: לגרום למישהו להסכים איתך; מכשול: משהו שעומד בדרך; פראי: חזק, פרוע ומוכן לתקוף; "
           "חרד: דואג ולא רגוע; מפואר: מרשים ויפה מאוד; להרהר: לחשוב על משהו בשקט ובעיון; "
           "נלהב: רוצה מאוד לעשות משהו; צפוף: דברים קרובים מאוד זה לזה; להעפיל: לעלות במאמץ אל מקום גבוה; "
           "חמלה: רצון לעזור למי שסובל; מבוהל: מפוחד ונסער מאוד; להידמות: להיראות כמו מישהו אחר או משהו אחר; "
           "נדיר: קשה למצוא אותו כי יש מעט ממנו",
        4: "קפדן: שם לב לכל פרט קטן; דו־משמעי: אפשר להבין אותו ביותר מדרך אחת; עמיד: מתאושש מהר מקשיים; "
           "רהוט: מדבר וכותב בצורה ברורה ויפה; בלתי נמנע: בטוח שיקרה; חרוץ: עובד קשה ובמסירות; "
           "מיטיב: עושה חסד ועוזר לאחרים; שליו: רגוע ושקט; חמקמק: קשה למצוא או לתפוס אותו; "
           "גלוי לב: אומר את האמת בפתיחות; מיושן: כבר לא משתמשים בו, לא מתאים לימינו; "
           "לבחון: להסתכל על משהו מקרוב ובקפידה; מאיים: נראה כאילו משהו רע עומד לקרות; נחוש: לא מוותר עד שמצליח; "
           "נרפה: איטי, בלי כוח ובלי חשק; צוהל: מלא שמחה, במיוחד אחרי הצלחה",
    },
}
