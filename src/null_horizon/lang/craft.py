"""Dragon-craft lines and the wyrm's Koboxora speech."""

from __future__ import annotations

_HAIL = "Guteviniyesu. Fama daga. Kine domu."
_ASK = "Fama meri. Guteviniyesu kine. "


def _gear(rows: tuple[tuple[str, str, str, str], ...], parts: tuple[str, str, str, str, str], hear: str, learn: str, consider: str, join: str) -> dict[str, str]:
    prefixes = (
        "NH_SHIP_PLATE", "NH_CORV_HULL", "NH_CORV_WING", "NH_CORV_GUN", "NH_CORV_ENG",
        "NH_HEAD_MOUNT", "NH_GUN_COAT", "NH_SCALE_CLOAK", "NH_HORN_CROWN",
    )
    out: dict[str, str] = {}
    for prefix, (name, lower, sub, desc) in zip(prefixes, rows):
        out[f"{prefix}_NAME"] = name
        out[f"{prefix}_NAME_L"] = lower
        out[f"{prefix}_SUB"] = sub
        out[f"{prefix}_DESC"] = desc
    out["NH_CORV_PARTS_NAME"] = parts[0]
    out["NH_CORV_PARTS_NAME_L"] = parts[1]
    out["NH_CORV_PARTS_SUB"] = parts[2]
    out["NH_CORV_PARTS_DESC"] = parts[3]
    out["NH_CORV_PARTS_BTN"] = parts[4]
    out["NH_WYRM_HAIL_TEXT"] = _HAIL
    out["NH_WYRM_OPT_HEAR"] = hear
    out["NH_WYRM_LEARN"] = learn
    out["NH_WYRM_CONSIDER"] = _ASK + consider
    out["NH_WYRM_OPT_JOIN"] = join
    return out


def _r(*rows: tuple[str, str, str, str]) -> tuple[tuple[str, str, str, str], ...]:
    return rows


EXTRA: dict[str, dict[str, str]] = {
    "French": _gear(_r(
        ("Plaque de vaisseau dragon", "plaque de vaisseau dragon", "Blindage de vaisseau", "Blindage de bouclier et de coque. Huit écailles et deux cornes. Armure lourde pour le vaisseau."),
        ("Plaque de corvette dragon", "plaque de corvette dragon", "Blindage de corvette", "Blindage de bouclier et de coque pour corvette. Dix écailles et un cœur. Tu construis encore la coque."),
        ("Aile de corvette dragon", "aile de corvette dragon", "Aile de corvette", "Un module d'aile. Six écailles. Il augmente la poussée et la maniabilité. Le kit tient l'aile physique."),
        ("Canon de corvette dragon", "canon de corvette dragon", "Canon de corvette", "Un module de canon. Trois cornes et deux sangs. Le kit tient le canon physique."),
        ("Moteur de corvette dragon", "moteur de corvette dragon", "Moteur de corvette", "Un module de moteur. Un cœur et deux sangs. Il augmente la vitesse de pulse et la poussée."),
        ("Tête de proue dragon", "tête de proue dragon", "Figure de proue", "Une tête de dragon pour le tableau de bord. Deux cornes et deux écailles. Installe-la, puis choisis-la dans le personnalisateur."),
        ("Revêtement d'arme dragon", "revêtement d'arme dragon", "Module d'arme", "Un revêtement pour le multitool. Deux cornes et quatre écailles. Il augmente les dégâts de projectile et de laser."),
        ("Cape d'écailles", "cape d'écailles", "Module de combinaison", "Une cape d'écailles. Six écailles. Elle approfondit le réservoir du jetpack et l'endurance."),
        ("Couronne de cornes", "couronne de cornes", "Module de combinaison", "Une couronne taillée dans des cornes. Deux cornes. Elle ajoute un lourd bonus de bouclier."),
    ), ("Kit de corvette dragon", "kit de corvette dragon", "Pièces de corvette", "Six écailles, deux cornes et un cœur. L'ouvrir donne une pièce de corvette de chaque sorte. Tu construis encore le vaisseau.", "Déballer"),
        "J'écoute", "Maîtrise chaque mot kobold", "Tu fais partie de la gloire. Bienvenue. Avance avec moi. Je vais y réfléchir.", "Demande-lui d'y réfléchir"),
    "Italian": _gear(_r(
        ("Piastra nave del drago", "piastra nave del drago", "Corazza della nave", "Corazza di scudo e scafo. Otto squame e due corna. Armatura pesante per la nave."),
        ("Piastra corvetta del drago", "piastra corvetta del drago", "Corazza della corvetta", "Corazza di scudo e scafo per corvetta. Dieci squame e un cuore. Lo scafo lo costruisci tu."),
        ("Ala corvetta del drago", "ala corvetta del drago", "Ala della corvetta", "Un modulo ala. Sei squame. Aumenta spinta e manovrabilità. Il kit tiene l'ala fisica."),
        ("Cannone corvetta del drago", "cannone corvetta del drago", "Cannone della corvetta", "Un modulo cannone. Tre corna e due sangui. Il kit tiene il cannone fisico."),
        ("Motore corvetta del drago", "motore corvetta del drago", "Motore della corvetta", "Un modulo motore. Un cuore e due sangui. Aumenta la velocità pulse e la spinta."),
        ("Polena del drago", "polena del drago", "Polena", "Una testa di drago per il cruscotto. Due corna e due squame. Installala, poi sceglila nel personalizzatore."),
        ("Rivestimento arma del drago", "rivestimento arma del drago", "Modulo arma", "Un rivestimento per il multitool. Due corna e quattro squame. Aumenta i danni di proiettile e laser."),
        ("Mantello di squame", "mantello di squame", "Modulo tuta", "Un mantello di squame. Sei squame. Approfondisce il serbatoio del jetpack e la resistenza."),
        ("Corona di corna", "corona di corna", "Modulo tuta", "Una corona tagliata dalle corna. Due corna. Aggiunge un pesante bonus allo scudo."),
    ), ("Kit corvetta del drago", "kit corvetta del drago", "Parti di corvetta", "Sei squame, due corna e un cuore. Usarlo dà una parte di corvetta di ogni tipo. La nave la costruisci tu.", "Apri"),
        "Ascolto", "Impara ogni parola kobold", "Sei parte della gloria. Benvenuto. Muoviti con me. Ti prenderò in considerazione.", "Chiedigli di considerarti"),
    "German": _gear(_r(
        ("Drachen-Schiffsbeplattung", "Drachen-Schiffsbeplattung", "Schiffsbeplattung", "Schild- und Rumpfbeplattung. Acht Schuppen und zwei Hörner. Schwere Panzerung für das Schiff."),
        ("Drachen-Korvettenplatte", "Drachen-Korvettenplatte", "Korvettenbeplattung", "Schild- und Rumpfbeplattung für die Korvette. Zehn Schuppen und ein Herz. Den Rumpf baust du selbst."),
        ("Drachen-Korvettenflügel", "Drachen-Korvettenflügel", "Korvettenflügel", "Ein Flügelmodul. Sechs Schuppen. Es hebt Schub und Handling. Der Bausatz hält den Flügel."),
        ("Drachen-Korvettengeschütz", "Drachen-Korvettengeschütz", "Korvettengeschütz", "Ein Geschützmodul. Drei Hörner und zwei Blut. Der Bausatz hält das Geschütz."),
        ("Drachen-Korvettenmotor", "Drachen-Korvettenmotor", "Korvettenmotor", "Ein Motormodul. Ein Herz und zwei Blut. Es hebt Pulsgeschwindigkeit und Schub."),
        ("Drachen-Galionsfigur", "Drachen-Galionsfigur", "Galionsfigur", "Ein Drachenkopf für das Armaturenbrett. Zwei Hörner und zwei Schuppen. Einbauen, dann im Anpasser wählen."),
        ("Drachen-Waffenüberzug", "Drachen-Waffenüberzug", "Waffenmodul", "Ein Überzug für das Multitool. Zwei Hörner und vier Schuppen. Er hebt Geschoss- und Laserschaden."),
        ("Schuppenmantel", "Schuppenmantel", "Anzugsmodul", "Ein Mantel aus Schuppen. Sechs Schuppen. Er vertieft den Jetpack-Tank und die Ausdauer."),
        ("Hornkrone", "Hornkrone", "Anzugsmodul", "Eine Krone aus Hörnern. Zwei Hörner. Sie gibt einen schweren Schildbonus."),
    ), ("Drachen-Korvettenbausatz", "Drachen-Korvettenbausatz", "Korvettenteile", "Sechs Schuppen, zwei Hörner und ein Herz. Die Nutzung gibt ein Korvettenteil jeder Art. Das Schiff baust du selbst.", "Auspacken"),
        "Ich höre", "Meistere jedes Koboldwort", "Du bist Teil des Ruhms. Willkommen. Beweg dich mit mir. Ich werde dich erwägen.", "Bitte es, dich zu erwägen"),
    "Spanish": _gear(_r(
        ("Placa de nave dragón", "placa de nave dragón", "Blindaje de nave", "Blindaje de escudo y casco. Ocho escamas y dos cuernos. Armadura pesada para la nave."),
        ("Placa de corbeta dragón", "placa de corbeta dragón", "Blindaje de corbeta", "Blindaje de escudo y casco de corbeta. Diez escamas y un corazón. El casco lo construyes tú."),
        ("Ala de corbeta dragón", "ala de corbeta dragón", "Ala de corbeta", "Un módulo de ala. Seis escamas. Sube el impulso y el manejo. El kit guarda el ala física."),
        ("Cañón de corbeta dragón", "cañón de corbeta dragón", "Cañón de corbeta", "Un módulo de cañón. Tres cuernos y dos sangres. El kit guarda el cañón físico."),
        ("Motor de corbeta dragón", "motor de corbeta dragón", "Motor de corbeta", "Un módulo de motor. Un corazón y dos sangres. Sube la velocidad de pulso y el impulso."),
        ("Mascarón de dragón", "mascarón de dragón", "Mascarón", "Una cabeza de dragón para el tablero. Dos cuernos y dos escamas. Instálala y elígela en el personalizador."),
        ("Revestimiento de arma dragón", "revestimiento de arma dragón", "Módulo de arma", "Un revestimiento para la multiherramienta. Dos cuernos y cuatro escamas. Sube el daño de proyectil y de láser."),
        ("Capa de escamas", "capa de escamas", "Módulo del traje", "Una capa de escamas. Seis escamas. Profundiza el tanque del jetpack y la resistencia."),
        ("Corona de cuernos", "corona de cuernos", "Módulo del traje", "Una corona tallada en cuernos. Dos cuernos. Añade un bonus de escudo pesado."),
    ), ("Kit de corbeta dragón", "kit de corbeta dragón", "Piezas de corbeta", "Seis escamas, dos cuernos y un corazón. Usarlo da una pieza de corbeta de cada tipo. La nave la construyes tú.", "Abrir"),
        "Escucho", "Domina cada palabra kobold", "Eres parte de la gloria. Bienvenida. Muévete conmigo. Voy a considerarte.", "Pídele que te considere"),
    "Russian": _gear(_r(
        ("Драконья обшивка корабля", "драконья обшивка корабля", "Обшивка корабля", "Обшивка щита и корпуса. Восемь чешуй и два рога. Тяжёлая броня корабля."),
        ("Драконья плита корвета", "драконья плита корвета", "Обшивка корвета", "Обшивка щита и корпуса корвета. Десять чешуй и одно сердце. Корпус ты строишь сам."),
        ("Драконье крыло корвета", "драконье крыло корвета", "Крыло корвета", "Модуль крыла. Шесть чешуй. Поднимает ускорение и управляемость. Набор хранит само крыло."),
        ("Драконья пушка корвета", "драконья пушка корвета", "Пушка корвета", "Модуль пушки. Три рога и две крови. Набор хранит саму пушку."),
        ("Драконий двигатель корвета", "драконий двигатель корвета", "Двигатель корвета", "Модуль двигателя. Одно сердце и две крови. Поднимает скорость пульса и ускорение."),
        ("Драконья носовая фигура", "драконья носовая фигура", "Носовая фигура", "Голова дракона для панели. Два рога и две чешуи. Установи её и выбери в настройке корабля."),
        ("Драконье покрытие оружия", "драконье покрытие оружия", "Модуль оружия", "Покрытие мультитула. Два рога и четыре чешуи. Поднимает урон снарядов и лазера."),
        ("Плащ из чешуи", "плащ из чешуи", "Модуль костюма", "Плащ из чешуи. Шесть чешуй. Углубляет бак джетпака и запас выносливости."),
        ("Корона из рогов", "корона из рогов", "Модуль костюма", "Корона из рогов. Два рога. Даёт тяжёлый бонус к щиту."),
    ), ("Драконий набор корвета", "драконий набор корвета", "Детали корвета", "Шесть чешуй, два рога и одно сердце. Использование даёт по одной детали каждого вида. Корабль ты строишь сам.", "Распаковать"),
        "Я слушаю", "Освой каждое слово кобольдов", "Ты часть славы. Добро пожаловать. Двигайся со мной. Я тебя обдумаю.", "Попроси его обдумать тебя"),
    "Polish": _gear(_r(
        ("Smocze poszycie statku", "smocze poszycie statku", "Poszycie statku", "Poszycie tarczy i kadłuba. Osiem łusek i dwa rogi. Ciężki pancerz statku."),
        ("Smocza płyta korwety", "smocza płyta korwety", "Poszycie korwety", "Poszycie tarczy i kadłuba korwety. Dziesięć łusek i jedno serce. Kadłub budujesz sam."),
        ("Smocze skrzydło korwety", "smocze skrzydło korwety", "Skrzydło korwety", "Moduł skrzydła. Sześć łusek. Podnosi ciąg i sterowność. Zestaw trzyma skrzydło."),
        ("Smocze działo korwety", "smocze działo korwety", "Działo korwety", "Moduł działa. Trzy rogi i dwie krwi. Zestaw trzyma działo."),
        ("Smoczy silnik korwety", "smoczy silnik korwety", "Silnik korwety", "Moduł silnika. Jedno serce i dwie krwi. Podnosi prędkość pulsu i ciąg."),
        ("Smocza figura dziobowa", "smocza figura dziobowa", "Figura dziobowa", "Głowa smoka na pulpit. Dwa rogi i dwie łuski. Zainstaluj ją i wybierz w dostosowaniu."),
        ("Smocza powłoka broni", "smocza powłoka broni", "Moduł broni", "Powłoka multitoola. Dwa rogi i cztery łuski. Podnosi obrażenia pocisków i lasera."),
        ("Płaszcz z łusek", "płaszcz z łusek", "Moduł skafandra", "Płaszcz z łusek. Sześć łusek. Pogłębia zbiornik jetpacka i wytrzymałość."),
        ("Korona z rogów", "korona z rogów", "Moduł skafandra", "Korona wycięta z rogów. Dwa rogi. Dodaje ciężki bonus tarczy."),
    ), ("Smoczy zestaw korwety", "smoczy zestaw korwety", "Części korwety", "Sześć łusek, dwa rogi i jedno serce. Użycie daje jedną część korwety każdego rodzaju. Statek budujesz sam.", "Rozpakuj"),
        "Słucham", "Opanuj każde słowo koboldów", "Jesteś częścią chwały. Witaj. Rusz ze mną. Rozważę cię.", "Poproś, by cię rozważył"),
    "Dutch": _gear(_r(
        ("Drakenschipbeplating", "drakenschipbeplating", "Scheepsbeplating", "Schild- en rompbeplating. Acht schubben en twee hoorns. Zwaar pantser voor het schip."),
        ("Drakenkorvetplaat", "drakenkorvetplaat", "Korvetbeplating", "Schild- en rompbeplating voor het korvet. Tien schubben en een hart. De romp bouw je zelf."),
        ("Drakenkorvetvleugel", "drakenkorvetvleugel", "Korvetvleugel", "Een vleugelmodule. Zes schubben. Verhoogt stuwkracht en wendbaarheid. De set houdt de vleugel."),
        ("Drakenkorvetkanon", "drakenkorvetkanon", "Korvetkanon", "Een kanonmodule. Drie hoorns en twee bloed. De set houdt het kanon."),
        ("Drakenkorvetmotor", "drakenkorvetmotor", "Korvetmotor", "Een motormodule. Een hart en twee bloed. Verhoogt pulssnelheid en stuwkracht."),
        ("Drakenboegbeeld", "drakenboegbeeld", "Boegbeeld", "Een drakenkop voor het dashboard. Twee hoorns en twee schubben. Installeer hem en kies hem in de aanpasser."),
        ("Drakenwapencoating", "drakenwapencoating", "Wapenmodule", "Een coating voor de multitool. Twee hoorns en vier schubben. Verhoogt projectiel- en laserschade."),
        ("Schubbenmantel", "schubbenmantel", "Pakmodule", "Een mantel van schubben. Zes schubben. Vergroot de jetpacktank en het uithoudingsvermogen."),
        ("Hoornkroon", "hoornkroon", "Pakmodule", "Een kroon uit hoorns. Twee hoorns. Geeft een zware schildbonus."),
    ), ("Drakenkorvetset", "drakenkorvetset", "Korvetonderdelen", "Zes schubben, twee hoorns en een hart. Gebruik geeft één korvetonderdeel van elke soort. Het schip bouw je zelf.", "Uitpakken"),
        "Ik luister", "Beheers elk koboldwoord", "Je bent deel van de roem. Welkom. Beweeg met me mee. Ik zal je overwegen.", "Vraag het je te overwegen"),
    "Portuguese": _gear(_r(
        ("Blindagem de nave dragão", "blindagem de nave dragão", "Blindagem da nave", "Blindagem de escudo e casco. Oito escamas e dois cornos. Armadura pesada para a nave."),
        ("Placa de corveta dragão", "placa de corveta dragão", "Blindagem da corveta", "Blindagem de escudo e casco da corveta. Dez escamas e um coração. O casco constróis tu."),
        ("Asa de corveta dragão", "asa de corveta dragão", "Asa da corveta", "Um módulo de asa. Seis escamas. Sobe o impulso e o manejo. O kit guarda a asa."),
        ("Canhão de corveta dragão", "canhão de corveta dragão", "Canhão da corveta", "Um módulo de canhão. Três cornos e dois sangues. O kit guarda o canhão."),
        ("Motor de corveta dragão", "motor de corveta dragão", "Motor da corveta", "Um módulo de motor. Um coração e dois sangues. Sobe a velocidade de pulso e o impulso."),
        ("Figura de proa dragão", "figura de proa dragão", "Figura de proa", "Uma cabeça de dragão para o painel. Dois cornos e duas escamas. Instala-a e escolhe-a no personalizador."),
        ("Revestimento de arma dragão", "revestimento de arma dragão", "Módulo de arma", "Um revestimento para a multiferramenta. Dois cornos e quatro escamas. Sobe o dano de projétil e de laser."),
        ("Capa de escamas", "capa de escamas", "Módulo do fato", "Uma capa de escamas. Seis escamas. Aprofunda o tanque do jetpack e a resistência."),
        ("Coroa de cornos", "coroa de cornos", "Módulo do fato", "Uma coroa talhada em cornos. Dois cornos. Acrescenta um bónus pesado de escudo."),
    ), ("Kit de corveta dragão", "kit de corveta dragão", "Peças de corveta", "Seis escamas, dois cornos e um coração. Usá-lo dá uma peça de corveta de cada tipo. A nave constróis tu.", "Abrir"),
        "Estou a ouvir", "Domina cada palavra kobold", "És parte da glória. Boas-vindas. Move-te comigo. Vou considerar-te.", "Pede-lhe que te considere"),
    "LatinAmericanSpanish": _gear(_r(
        ("Placa de nave dragón", "placa de nave dragón", "Blindaje de nave", "Blindaje de escudo y casco. Ocho escamas y dos cuernos. Armadura pesada para la nave."),
        ("Placa de corbeta dragón", "placa de corbeta dragón", "Blindaje de corbeta", "Blindaje de escudo y casco de corbeta. Diez escamas y un corazón. El casco lo construyes tú."),
        ("Ala de corbeta dragón", "ala de corbeta dragón", "Ala de corbeta", "Un módulo de ala. Seis escamas. Sube el impulso y el manejo. El kit guarda el ala física."),
        ("Cañón de corbeta dragón", "cañón de corbeta dragón", "Cañón de corbeta", "Un módulo de cañón. Tres cuernos y dos sangres. El kit guarda el cañón físico."),
        ("Motor de corbeta dragón", "motor de corbeta dragón", "Motor de corbeta", "Un módulo de motor. Un corazón y dos sangres. Sube la velocidad de pulso y el impulso."),
        ("Mascarón de dragón", "mascarón de dragón", "Mascarón", "Una cabeza de dragón para el tablero. Dos cuernos y dos escamas. Instálala y elígela en el personalizador."),
        ("Revestimiento de arma dragón", "revestimiento de arma dragón", "Módulo de arma", "Un revestimiento para la multiherramienta. Dos cuernos y cuatro escamas. Sube el daño de proyectil y de láser."),
        ("Capa de escamas", "capa de escamas", "Módulo del traje", "Una capa de escamas. Seis escamas. Profundiza el tanque del jetpack y la resistencia."),
        ("Corona de cuernos", "corona de cuernos", "Módulo del traje", "Una corona tallada en cuernos. Dos cuernos. Añade un bonus de escudo pesado."),
    ), ("Kit de corbeta dragón", "kit de corbeta dragón", "Piezas de corbeta", "Seis escamas, dos cuernos y un corazón. Usarlo da una pieza de corbeta de cada tipo. La nave la construyes tú.", "Abrir"),
        "Escucho", "Domina cada palabra kobold", "Eres parte de la gloria. Bienvenida. Muévete conmigo. Voy a considerarte.", "Pídele que te considere"),
    "BrazilianPortuguese": _gear(_r(
        ("Blindagem de nave dragão", "blindagem de nave dragão", "Blindagem da nave", "Blindagem de escudo e casco. Oito escamas e dois chifres. Armadura pesada para a nave."),
        ("Placa de corveta dragão", "placa de corveta dragão", "Blindagem da corveta", "Blindagem de escudo e casco da corveta. Dez escamas e um coração. O casco você constrói."),
        ("Asa de corveta dragão", "asa de corveta dragão", "Asa da corveta", "Um módulo de asa. Seis escamas. Sobe o impulso e a manobra. O kit guarda a asa."),
        ("Canhão de corveta dragão", "canhão de corveta dragão", "Canhão da corveta", "Um módulo de canhão. Três chifres e dois sangues. O kit guarda o canhão."),
        ("Motor de corveta dragão", "motor de corveta dragão", "Motor da corveta", "Um módulo de motor. Um coração e dois sangues. Sobe a velocidade de pulso e o impulso."),
        ("Figura de proa dragão", "figura de proa dragão", "Figura de proa", "Uma cabeça de dragão para o painel. Dois chifres e duas escamas. Instale e escolha no personalizador."),
        ("Revestimento de arma dragão", "revestimento de arma dragão", "Módulo de arma", "Um revestimento para a multiferramenta. Dois chifres e quatro escamas. Sobe o dano de projétil e de laser."),
        ("Capa de escamas", "capa de escamas", "Módulo do traje", "Uma capa de escamas. Seis escamas. Aprofunda o tanque do jetpack e a resistência."),
        ("Coroa de chifres", "coroa de chifres", "Módulo do traje", "Uma coroa talhada em chifres. Dois chifres. Acrescenta um bônus pesado de escudo."),
    ), ("Kit de corveta dragão", "kit de corveta dragão", "Peças de corveta", "Seis escamas, dois chifres e um coração. Usar dá uma peça de corveta de cada tipo. A nave você constrói.", "Abrir"),
        "Estou ouvindo", "Domine cada palavra kobold", "Você é parte da glória. Boas-vindas. Mova-se comigo. Vou considerar você.", "Peça para ele considerar você"),
    "SimplifiedChinese": _gear(_r(
        ("龙舰装甲", "龙舰装甲", "舰船装甲", "护盾与船体装甲。八片鳞和两只角。这是舰船的重甲。"),
        ("龙护卫舰装甲", "龙护卫舰装甲", "护卫舰装甲", "护卫舰的护盾与船体装甲。十片鳞和一颗心。船体仍由你来造。"),
        ("龙护卫舰机翼", "龙护卫舰机翼", "护卫舰机翼", "机翼模块。六片鳞。提升推进和操控。套件里有实体机翼。"),
        ("龙护卫舰炮", "龙护卫舰炮", "护卫舰炮", "火炮模块。三只角和两份血。套件里有实体火炮。"),
        ("龙护卫舰引擎", "龙护卫舰引擎", "护卫舰引擎", "引擎模块。一颗心和两份血。提升脉冲速度和推进。"),
        ("龙船首像", "龙船首像", "船首饰", "仪表台上的龙头。两只角和两片鳞。装上后在舰船定制里选用。"),
        ("龙武器涂层", "龙武器涂层", "武器模块", "多功能工具的涂层。两只角和四片鳞。提升弹药和激光伤害。"),
        ("鳞披风", "鳞披风", "护套模块", "鳞片披风。六片鳞。加深喷气背包的燃料槽和耐力。"),
        ("角王冠", "角王冠", "护套模块", "用角刻成的王冠。两只角。增加厚重的护盾加成。"),
    ), ("龙护卫舰套件", "龙护卫舰套件", "护卫舰零件", "六片鳞、两只角和一颗心。使用后得到每一种护卫舰零件各一件。船仍由你来造。", "拆开"),
        "我在听", "掌握每一个狗头人词", "你是荣耀的一部分。欢迎。与我同行。我会考虑你。", "请它考虑你"),
    "TraditionalChinese": _gear(_r(
        ("龍艦裝甲", "龍艦裝甲", "艦船裝甲", "護盾與船體裝甲。八片鱗和兩隻角。這是艦船的重甲。"),
        ("龍護衛艦裝甲", "龍護衛艦裝甲", "護衛艦裝甲", "護衛艦的護盾與船體裝甲。十片鱗和一顆心。船體仍由你來造。"),
        ("龍護衛艦機翼", "龍護衛艦機翼", "護衛艦機翼", "機翼模組。六片鱗。提升推進和操控。套件裡有實體機翼。"),
        ("龍護衛艦砲", "龍護衛艦砲", "護衛艦砲", "火砲模組。三隻角和兩份血。套件裡有實體火砲。"),
        ("龍護衛艦引擎", "龍護衛艦引擎", "護衛艦引擎", "引擎模組。一顆心和兩份血。提升脈衝速度和推進。"),
        ("龍船首像", "龍船首像", "船首飾", "儀表台上的龍頭。兩隻角和兩片鱗。裝上後在艦船定製裡選用。"),
        ("龍武器塗層", "龍武器塗層", "武器模組", "多功能工具的塗層。兩隻角和四片鱗。提升彈藥和雷射傷害。"),
        ("鱗披風", "鱗披風", "護套模組", "鱗片披風。六片鱗。加深噴氣背包的燃料槽和耐力。"),
        ("角王冠", "角王冠", "護套模組", "用角刻成的王冠。兩隻角。增加厚重的護盾加成。"),
    ), ("龍護衛艦套件", "龍護衛艦套件", "護衛艦零件", "六片鱗、兩隻角和一顆心。使用後得到每一種護衛艦零件各一件。船仍由你來造。", "拆開"),
        "我在聽", "掌握每一個狗頭人詞", "你是榮耀的一部分。歡迎。與我同行。我會考慮你。", "請它考慮你"),
    "Korean": _gear(_r(
        ("용 함선 장갑", "용 함선 장갑", "함선 장갑", "방패와 선체 장갑. 비늘 여덟과 뿔 둘. 함선의 무거운 장갑이다."),
        ("용 코르벳 장갑", "용 코르벳 장갑", "코르벳 장갑", "코르벳의 방패와 선체 장갑. 비늘 열과 심장 하나. 선체는 네가 만든다."),
        ("용 코르벳 날개", "용 코르벳 날개", "코르벳 날개", "날개 모듈. 비늘 여섯. 부스트와 조향을 올린다. 키트에 실물 날개가 있다."),
        ("용 코르벳 포", "용 코르벳 포", "코르벳 포", "포 모듈. 뿔 셋과 피 둘. 키트에 실물 포가 있다."),
        ("용 코르벳 엔진", "용 코르벳 엔진", "코르벳 엔진", "엔진 모듈. 심장 하나와 피 둘. 펄스 속도와 부스트를 올린다."),
        ("용 선수상", "용 선수상", "선수 장식", "계기판의 용 머리. 뿔 둘과 비늘 둘. 장착한 뒤 함선 꾸미기에서 고른다."),
        ("용 무기 코팅", "용 무기 코팅", "무기 모듈", "멀티툴 코팅. 뿔 둘과 비늘 넷. 투사체와 레이저 피해를 올린다."),
        ("비늘 망토", "비늘 망토", "슈트 모듈", "비늘 망토. 비늘 여섯. 제트팩 탱크와 체력을 깊게 한다."),
        ("뿔 왕관", "뿔 왕관", "슈트 모듈", "뿔로 깎은 왕관. 뿔 둘. 무거운 방패 보너스를 더한다."),
    ), ("용 코르벳 키트", "용 코르벳 키트", "코르벳 부품", "비늘 여섯, 뿔 둘, 심장 하나. 쓰면 모든 종류의 코르벳 부품을 하나씩 받는다. 배는 네가 만든다.", "열기"),
        "듣고 있다", "코볼트 단어를 모두 익혀라", "너는 영광의 일부다. 환영한다. 나와 함께 움직여라. 너를 고려하겠다.", "너를 고려해 달라고 청하라"),
    "Japanese": _gear(_r(
        ("竜の艦装甲", "竜の艦装甲", "艦の装甲", "盾と船体の装甲。鱗八枚と角二本。艦のための重い装甲。"),
        ("竜のコルベット装甲", "竜のコルベット装甲", "コルベットの装甲", "コルベットの盾と船体の装甲。鱗十枚と心臓一つ。船体は自分で組む。"),
        ("竜のコルベット翼", "竜のコルベット翼", "コルベットの翼", "翼モジュール。鱗六枚。ブーストと機動が上がる。キットに実物の翼がある。"),
        ("竜のコルベット砲", "竜のコルベット砲", "コルベットの砲", "砲モジュール。角三本と血二つ。キットに実物の砲がある。"),
        ("竜のコルベット機関", "竜のコルベット機関", "コルベットの機関", "機関モジュール。心臓一つと血二つ。パルス速度とブーストが上がる。"),
        ("竜の船首像", "竜の船首像", "船首の頭", "計器台の竜の頭。角二本と鱗二枚。取り付けてから艦の装飾で選ぶ。"),
        ("竜の武器被膜", "竜の武器被膜", "武器モジュール", "マルチツールの被膜。角二本と鱗四枚。実弾とレーザーの威力を上げる。"),
        ("鱗の外套", "鱗の外套", "スーツモジュール", "鱗の外套。鱗六枚。ジェットパックの槽とスタミナを深くする。"),
        ("角の冠", "角の冠", "スーツモジュール", "角から削った冠。角二本。重い盾の加成を足す。"),
    ), ("竜のコルベットキット", "竜のコルベットキット", "コルベットの部品", "鱗六枚、角二本、心臓一つ。使うと各種のコルベット部品を一つずつ得る。船は自分で組む。", "開く"),
        "聞いている", "コボルドの言葉をすべて覚えよ", "お前は栄光の一部だ。ようこそ。共に動け。考慮しよう。", "考慮を請え"),
}

_BODY = {
    "French": "Ouvre-la. Tu obtiens des écailles, du sang, des cornes, un cœur et l'œuf, tu apprends la plaque de combinaison, la potion, la plaque de vaisseau, le kit de corvette, le revêtement d'arme, la cape, la couronne et la tête de proue, et Chasseur de dragons monte d'un.",
    "Italian": "Aprila. Ottieni squame, sangue, corna, un cuore e l'uovo, impari la piastra della tuta, la pozione, la piastra della nave, il kit della corvetta, il rivestimento, il mantello, la corona e la polena, e Cacciatore di draghi sale di uno.",
    "German": "Öffne ihn. Du bekommst Schuppen, Blut, Hörner, ein Herz und das Ei, du lernst Anzugsplatte, Trank, Schiffsbeplattung, Korvettenbausatz, Waffenüberzug, Mantel, Krone und Galionsfigur, und Drachenjäger steigt um eins.",
    "Spanish": "Ábrelo. Consigues escamas, sangre, cuernos, un corazón y el huevo, aprendes la placa del traje, el brebaje, la placa de nave, el kit de corbeta, el revestimiento, la capa, la corona y el mascarón, y Cazador de dragones sube uno.",
    "Russian": "Открой. Получишь чешую, кровь, рога, сердце и яйцо, узнаешь пластину костюма, отвар, обшивку корабля, набор корвета, покрытие оружия, плащ, корону и носовую фигуру, и Охотник на драконов вырастет на один.",
    "Polish": "Otwórz. Dostaniesz łuski, krew, rogi, serce i jajo, nauczysz się płyty skafandra, naparu, poszycia statku, zestawu korwety, powłoki broni, płaszcza, korony i figury dziobowej, a Łowca smoków wzrośnie o jeden.",
    "Dutch": "Open het. Je krijgt schubben, bloed, hoorns, een hart en het ei, je leert de pakplaat, de dronk, de scheepsbeplating, de korvetset, de wapencoating, de mantel, de kroon en het boegbeeld, en Drakenjager gaat één omhoog.",
    "Portuguese": "Abre-a. Recebes escamas, sangue, cornos, um coração e o ovo, aprendes a placa do fato, a poção, a blindagem da nave, o kit da corveta, o revestimento, a capa, a coroa e a figura de proa, e Caçador de dragões sobe um.",
    "LatinAmericanSpanish": "Ábrelo. Consigues escamas, sangre, cuernos, un corazón y el huevo, aprendes la placa del traje, el brebaje, la placa de nave, el kit de corbeta, el revestimiento, la capa, la corona y el mascarón, y Cazador de dragones sube uno.",
    "BrazilianPortuguese": "Abra. Você ganha escamas, sangue, chifres, um coração e o ovo, aprende a placa do traje, a poção, a blindagem da nave, o kit da corveta, o revestimento, a capa, a coroa e a figura de proa, e Caçador de dragões sobe um.",
    "SimplifiedChinese": "打开它。你会得到鳞、血、角、心和蛋，学会护套甲、龙药、舰装甲、护卫舰套件、武器涂层、披风、王冠和船首像，猎龙者加一。",
    "TraditionalChinese": "打開它。你會得到鱗、血、角、心和蛋，學會護套甲、龍藥、艦裝甲、護衛艦套件、武器塗層、披風、王冠和船首像，獵龍者加一。",
    "Korean": "열어라. 비늘, 피, 뿔, 심장, 알을 얻고, 슈트 판, 약, 함선 장갑, 코르벳 키트, 무기 코팅, 망토, 왕관, 선수상을 배우며, 드래곤 사냥꾼이 하나 오른다.",
    "Japanese": "開け。鱗、血、角、心臓、卵が手に入り、スーツの板、薬、艦装甲、コルベットキット、武器被膜、外套、冠、船首像を覚え、竜狩人が一つ増える。",
}

_WYRM_DESC = {
    "French": "Pulse dans l'espace et réponds au wyrm. Il parle Koboxora. Maîtrise chaque mot kobold et il te considérera. S'il accepte, tu reçois un module de vaisseau et un jeu de pièces de corvette. Le module ne dépense ni carburant de décollage ni carburant de pulse. Le wyrm ne devient pas une coque finie.",
    "Italian": "Fai pulse nello spazio e rispondi al wyrm. Parla Koboxora. Impara ogni parola kobold e ti prenderà in considerazione. Se accetta, ricevi un modulo della nave e un set di parti di corvetta. Il modulo non spende carburante di decollo né di pulse. Il wyrm non diventa uno scafo finito.",
    "German": "Pulsiere im All und antworte dem Wyrm. Er spricht Koboxora. Meistere jedes Koboldwort, dann wird er dich erwägen. Nimmt er an, bekommst du ein Schiffsmodul und einen Satz Korvettenteile. Das Modul verbraucht keinen Starttreibstoff und keinen Pulstreibstoff. Der Wyrm wird kein fertiger Rumpf.",
    "Spanish": "Haz pulso en el espacio y responde al wyrm. Habla Koboxora. Domina cada palabra kobold y te considerará. Si acepta, recibes un módulo de nave y un juego de piezas de corbeta. El módulo no gasta combustible de despegue ni de pulso. El wyrm no se vuelve un casco terminado.",
    "Russian": "Пульсируй в космосе и ответь вирму. Он говорит на Koboxora. Освой каждое слово кобольдов, и он тебя обдумает. Если согласится, получишь модуль корабля и набор деталей корвета. Модуль не тратит топливо взлёта и пульса. Вирм не становится готовым корпусом.",
    "Polish": "Pulsuj w kosmosie i odpowiedz wyrmowi. Mówi Koboxora. Opanuj każde słowo koboldów, a cię rozważy. Jeśli przyjmie, dostajesz moduł statku i zestaw części korwety. Moduł nie zużywa paliwa startu ani pulsu. Wyrm nie staje się gotowym kadłubem.",
    "Dutch": "Pulse in de ruimte en antwoord de wyrm. Hij spreekt Koboxora. Beheers elk koboldwoord en hij zal je overwegen. Als hij ja zegt, krijg je een scheepsmodule en een set korvetonderdelen. De module verbruikt geen startbrandstof en geen pulsebrandstof. De wyrm wordt geen afgebouwde romp.",
    "Portuguese": "Faz pulso no espaço e responde ao wyrm. Fala Koboxora. Domina cada palavra kobold e ele vai considerar-te. Se aceitar, recebes um módulo de nave e um conjunto de peças de corveta. O módulo não gasta combustível de descolagem nem de pulso. O wyrm não se torna um casco acabado.",
    "LatinAmericanSpanish": "Haz pulso en el espacio y responde al wyrm. Habla Koboxora. Domina cada palabra kobold y te considerará. Si acepta, recibes un módulo de nave y un juego de piezas de corbeta. El módulo no gasta combustible de despegue ni de pulso. El wyrm no se vuelve un casco terminado.",
    "BrazilianPortuguese": "Faça pulso no espaço e responda ao wyrm. Ele fala Koboxora. Domine cada palavra kobold e ele vai considerar você. Se aceitar, você recebe um módulo de nave e um conjunto de peças de corveta. O módulo não gasta combustível de decolagem nem de pulso. O wyrm não vira um casco pronto.",
    "SimplifiedChinese": "在太空中脉冲并应答虚空龙。它说 Koboxora。掌握每一个狗头人词，它才会考虑你。如果它接受，你会得到一个舰船模块和一套护卫舰零件。模块不消耗起飞燃料，也不消耗脉冲燃料。虚空龙不会变成一艘造好的船体。",
    "TraditionalChinese": "在太空中脈衝並應答虛空龍。它說 Koboxora。掌握每一個狗頭人詞，它才會考慮你。如果它接受，你會得到一個艦船模組和一套護衛艦零件。模組不消耗起飛燃料，也不消耗脈衝燃料。虛空龍不會變成一艘造好的船體。",
    "Korean": "우주에서 펄스하고 웜에게 대답하라. 웜은 Koboxora로 말한다. 코볼트 단어를 모두 익혀야 너를 고려한다. 받아들이면 함선 모듈과 코르벳 부품 한 세트를 받는다. 모듈은 이륙 연료도 펄스 연료도 쓰지 않는다. 웜은 완성된 선체가 되지 않는다.",
    "Japanese": "宇宙でパルスし、ワームに応えよ。ワームは Koboxora を話す。コボルドの言葉をすべて覚えて初めて、考慮する。受け入れれば艦のモジュールとコルベット部品一式を得る。モジュールは発進燃料もパルス燃料も使わない。ワームは完成した船体にはならない。",
}

for _language, _text in _BODY.items():
    EXTRA[_language]["NH_DRAGON_BODY_DESC"] = _text
for _language, _text in _WYRM_DESC.items():
    EXTRA[_language]["NH_WYRM_DESC_1"] = _text
