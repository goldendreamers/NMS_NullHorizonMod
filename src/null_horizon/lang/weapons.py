"""Item text for the sci-fi weapons. English is the source line.

Latin American Spanish uses the same wording as Spanish for these short lines.
Tencent Chinese is filled from simplified Chinese when the loc table is written.
"""

from __future__ import annotations

import re
from xml.sax.saxutils import escape

from null_horizon.weapon_catalog import ALL_GEAR, CLASSES, DEALER_LOC, ELEMENTS, MARKS

COLUMN_ORDER = (
    "English",
    "French",
    "Italian",
    "German",
    "Spanish",
    "Russian",
    "Polish",
    "Dutch",
    "Portuguese",
    "LatinAmericanSpanish",
    "BrazilianPortuguese",
    "SimplifiedChinese",
    "TraditionalChinese",
    "TencentChinese",
    "Korean",
    "Japanese",
    "USEnglish",
)

_LANGS = (
    "English",
    "French",
    "Italian",
    "German",
    "Spanish",
    "Russian",
    "Polish",
    "Dutch",
    "Portuguese",
    "BrazilianPortuguese",
    "SimplifiedChinese",
    "TraditionalChinese",
    "Korean",
    "Japanese",
)

_BAD = '"&<'
_WEAPON_KEYS = (
    "name",
    "grade",
    "level",
    "kind",
    "damage",
    "range_m",
    "element",
    "fire_rate",
    "heat",
    "accuracy",
    "knockback",
    "charge",
    "magazine",
    "status",
    "crit",
    "charge_pool",
    "fuel",
    "price",
    "buyback",
    "recipe",
    "clip",
)
_UPGRADE_KEYS = ("name", "parent", "label", "bonus", "price", "buyback")


def _columns(values: tuple[str, ...]) -> dict[str, str]:
    if len(values) != len(_LANGS):
        raise ValueError(f"expected {len(_LANGS)} languages, got {len(values)}")
    return dict(zip(_LANGS, values))


def _table(rows: tuple[tuple[str, tuple[str, ...]], ...]) -> dict[str, dict[str, str]]:
    built = {language: {} for language in _LANGS}
    for key, values in rows:
        for language, text in _columns(values).items():
            built[language][key] = text
    return built


def num(value: float | int) -> str:
    number = float(value)
    if number.is_integer():
        return str(int(number))
    return f"{number:.2f}".rstrip("0").rstrip(".")


MARK = _table((
    ("lattice", ("Lattice", "Treillis", "Reticolo", "Gitter", "Celosía", "Решётка", "Kratownica", "Tralie", "Treliça", "Treliça", "格栅", "格柵", "격자", "格子")),
    ("prism", ("Prism", "Prisme", "Prisma", "Prisma", "Prisma", "Призма", "Pryzmat", "Prisma", "Prisma", "Prisma", "棱镜", "稜鏡", "프리즘", "プリズム")),
    ("return", ("Return", "Retour", "Ritorno", "Rückkehr", "Retorno", "Возврат", "Powrót", "Terugkeer", "Retorno", "Retorno", "回返", "回返", "귀환", "帰還")),
    ("nova", ("Nova", "Nova", "Nova", "Nova", "Nova", "Нова", "Nova", "Nova", "Nova", "Nova", "新星", "新星", "신성", "新星")),
    ("ion", ("Ion", "Ion", "Ione", "Ion", "Ion", "Ион", "Jon", "Ion", "Ião", "Íon", "离子", "離子", "이온", "イオン")),
    ("filament", ("Filament", "Filament", "Filamento", "Faden", "Filamento", "Нить", "Włókno", "Draad", "Filamento", "Filamento", "灯丝", "燈絲", "필라멘트", "フィラメント")),
    ("starline", ("Starline", "Stellaire", "Stellare", "Sternlinie", "Estelar", "Звезда", "Gwiazda", "Sterlijn", "Estelar", "Estelar", "星线", "星線", "별빛", "星線")),
    ("shard", ("Shard", "Éclat", "Scheggia", "Splitter", "Esquirla", "Осколок", "Odłamek", "Scherf", "Estilhaço", "Estilhaço", "碎片", "碎片", "파편", "破片")),
    ("halo", ("Halo", "Halo", "Alone", "Halo", "Halo", "Ореол", "Halo", "Halo", "Halo", "Halo", "光环", "光環", "후광", "光輪")),
    ("vector", ("Vector", "Vecteur", "Vettore", "Vektor", "Vector", "Вектор", "Wektor", "Vector", "Vetor", "Vetor", "矢量", "向量", "벡터", "ベクトル")),
))

KIND = _table((
    ("Saber", ("Saber", "Sabre", "Sciabola", "Säbel", "Sable", "Сабля", "Szabla", "Sabel", "Sabre", "Sabre", "光刃", "光刃", "광검", "光刃")),
    ("Throw", ("Boomerang", "Boomerang", "Boomerang", "Bumerang", "Bumerán", "Бумеранг", "Bumerang", "Boemerang", "Bumerangue", "Bumerangue", "回旋镖", "迴旋鏢", "부메랑", "ブーメラン")),
    ("Disc", ("Disc", "Disque", "Disco", "Scheibe", "Disco", "Диск", "Dysk", "Schijf", "Disco", "Disco", "圆盘", "圓盤", "원반", "円盤")),
    ("Lance", ("Lance", "Lance", "Lancia", "Lanze", "Lanza", "Копьё", "Włócznia", "Lans", "Lança", "Lança", "长枪", "長槍", "창", "槍")),
    ("Caster", ("Caster", "Lanceur", "Lanciatore", "Werfer", "Lanzador", "Метатель", "Miotacz", "Werper", "Lançador", "Lançador", "施法器", "施法器", "시전기", "射撃器")),
    ("Bow", ("Bow", "Arc", "Arco", "Bogen", "Arco", "Лук", "Łuk", "Boog", "Arco", "Arco", "弓", "弓", "활", "弓")),
))

LABEL = _table((
    ("bounce", ("Bounce", "Rebond", "Rimbalzo", "Abpraller", "Rebote", "Отскок", "Odbicie", "Stuiter", "Ressalto", "Ressalto", "反弹", "反彈", "튕김", "跳ね返り")),
    ("bullets", ("Bullets", "Balles", "Proiettili", "Geschosse", "Balas", "Пули", "Pociski", "Kogels", "Balas", "Balas", "弹数", "彈數", "탄환", "弾数")),
    ("burn_dps", ("Burn", "Brûlure", "Bruciatura", "Brand", "Quemadura", "Ожог", "Oparzenie", "Brand", "Queimadura", "Queimadura", "灼烧", "灼燒", "화상", "炎上")),
    ("burn_mult", ("Burn strength", "Force de brûlure", "Forza della bruciatura", "Brandstärke", "Fuerza de quemadura", "Сила ожога", "Siła oparzenia", "Brandkracht", "Força da queimadura", "Força da queimadura", "灼烧强度", "灼燒強度", "화상 강도", "炎上の強さ")),
    ("burn_time", ("Burn time", "Durée de brûlure", "Durata della bruciatura", "Branddauer", "Duración de quemadura", "Время ожога", "Czas oparzenia", "Brandduur", "Duração da queimadura", "Duração da queimadura", "灼烧时间", "灼燒時間", "화상 시간", "炎上時間")),
    ("burst", ("Burst", "Rafale", "Raffica", "Salve", "Ráfaga", "Очередь", "Seria", "Stoten", "Rajada", "Rajada", "爆发", "爆發", "연사", "バースト")),
    ("burst_cap", ("Burst cap", "Plafond de rafale", "Tetto di raffica", "Salvengrenze", "Tope de ráfaga", "Предел очереди", "Limit serii", "Stootlimiet", "Teto de rajada", "Teto de rajada", "爆发上限", "爆發上限", "연사 한도", "バースト上限")),
    ("burst_cd", ("Burst wait", "Attente de rafale", "Attesa di raffica", "Salvenpause", "Espera de ráfaga", "Пауза очереди", "Pauza serii", "Stootpauze", "Espera de rajada", "Espera de rajada", "爆发间隔", "爆發間隔", "연사 대기", "バースト待ち")),
    ("charge_time", ("Charge time", "Temps de charge", "Tempo di carica", "Ladezeit", "Tiempo de carga", "Время заряда", "Czas ładowania", "Laadtijd", "Tempo de carga", "Tempo de carga", "蓄力时间", "蓄力時間", "충전 시간", "チャージ時間")),
    ("clip", ("Magazine", "Chargeur", "Caricatore", "Magazin", "Cargador", "Магазин", "Magazynek", "Magazijn", "Carregador", "Carregador", "弹匣", "彈匣", "탄창", "マガジン")),
    ("cluster", ("Cluster", "Grappe", "Grappolo", "Schwarm", "Racimo", "Кассета", "Wiązka", "Tros", "Cacho", "Cacho", "集束", "集束", "집속", "クラスター")),
    ("cooldown", ("Cooldown", "Recharge", "Recupero", "Abklingzeit", "Enfriamiento", "Перезарядка", "Odnowienie", "Afkoeling", "Recarga", "Recarga", "冷却", "冷卻", "재사용", "クールダウン")),
    ("core", ("Core", "Noyau", "Nucleo", "Kern", "Núcleo", "Ядро", "Rdzeń", "Kern", "Núcleo", "Núcleo", "核心", "核心", "핵심", "核")),
    ("damage", ("Damage", "Dégâts", "Danni", "Schaden", "Daño", "Урон", "Obrażenia", "Schade", "Dano", "Dano", "伤害", "傷害", "피해", "ダメージ")),
    ("drain", ("Heat drain", "Drain de chaleur", "Scarico di calore", "Hitzeabfluss", "Drenaje de calor", "Сброс тепла", "Zrzut ciepła", "Hitteafvoer", "Dreno de calor", "Dreno de calor", "热量消耗", "熱量消耗", "열 소모", "熱消費")),
    ("edge", ("Edge", "Tranchant", "Filo", "Schneide", "Filo", "Кромка", "Krawędź", "Snede", "Gume", "Gume", "刃口", "刃口", "날", "刃")),
    ("extra_speed", ("Extra speed", "Vitesse en plus", "Velocità extra", "Extragang", "Velocidad extra", "Доп. скорость", "Dodatkowa prędkość", "Extra snelheid", "Velocidade extra", "Velocidade extra", "额外速度", "額外速度", "추가 속도", "追加速度")),
    ("grenade", ("Grenade", "Grenade", "Granata", "Granate", "Granada", "Граната", "Granat", "Granaat", "Granada", "Granada", "榴弹", "榴彈", "수류탄", "グレネード")),
    ("guard", ("Guard", "Garde", "Guardia", "Parieren", "Guardia", "Гарда", "Garda", "Gevest", "Guarda", "Guarda", "护手", "護手", "가드", "鍔")),
    ("homing", ("Homing", "Guidage", "Ricerca", "Zielsuche", "Guiado", "Самонаведение", "Naprowadzanie", "Zoeker", "Busca", "Busca", "追踪", "追蹤", "유도", "誘導")),
    ("impact", ("Impact", "Impact", "Impatto", "Aufprall", "Impacto", "Удар", "Uderzenie", "Inslag", "Impacto", "Impacto", "冲击", "衝擊", "충격", "衝撃")),
    ("lattice", ("Lattice", "Treillis", "Reticolo", "Gitter", "Celosía", "Решётка", "Kratownica", "Tralie", "Treliça", "Treliça", "格栅", "格柵", "격자", "格子")),
    ("melee", ("Melee", "Mêlée", "Mischia", "Nahkampf", "Cuerpo a cuerpo", "Ближний бой", "Walka wręcz", "Nabij", "Corpo a corpo", "Corpo a corpo", "近战", "近戰", "근접", "近接")),
    ("radius", ("Radius", "Rayon", "Raggio", "Radius", "Radio", "Радиус", "Promień", "Straal", "Raio", "Raio", "半径", "半徑", "반경", "半径")),
    ("rail", ("Rail", "Rail", "Rotaia", "Schiene", "Raíl", "Рельс", "Szyna", "Rail", "Trilho", "Trilho", "磁轨", "磁軌", "레일", "レール")),
    ("range", ("Range", "Portée", "Gittata", "Reichweite", "Alcance", "Дальность", "Zasięg", "Bereik", "Alcance", "Alcance", "射程", "射程", "사거리", "射程")),
    ("rate", ("Fire rate", "Cadence", "Cadenza", "Feuerrate", "Cadencia", "Темп стрельбы", "Szybkostrzelność", "Vuursnelheid", "Cadência", "Cadência", "射速", "射速", "연사 속도", "連射速度")),
    ("recoil", ("Recoil", "Recul", "Rinculo", "Rückstoß", "Retroceso", "Отдача", "Odrzut", "Terugslag", "Recuo", "Recuo", "后坐", "後座", "반동", "反動")),
    ("reload", ("Reload", "Rechargement", "Ricarica", "Nachladen", "Recarga", "Перезарядка", "Przeładowanie", "Herladen", "Recarregar", "Recarregar", "装填", "裝填", "재장전", "リロード")),
    ("speed", ("Speed", "Vitesse", "Velocità", "Geschwindigkeit", "Velocidad", "Скорость", "Prędkość", "Snelheid", "Velocidade", "Velocidade", "速度", "速度", "속도", "速度")),
    ("spread", ("Spread", "Dispersion", "Dispersione", "Streuung", "Dispersión", "Разброс", "Rozrzut", "Spreiding", "Dispersão", "Dispersão", "散布", "散布", "분산", "拡散")),
    ("stun", ("Stun", "Étourdissement", "Stordimento", "Betäubung", "Aturdimiento", "Оглушение", "Ogłuszenie", "Verlamming", "Atordoamento", "Atordoamento", "眩晕", "眩暈", "기절", "スタン")),
    ("stun_power", ("Stun power", "Force d'étourdissement", "Forza di stordimento", "Betäubungskraft", "Fuerza de aturdimiento", "Сила оглушения", "Siła ogłuszenia", "Verlammingskracht", "Força de atordoamento", "Força de atordoamento", "眩晕强度", "眩暈強度", "기절 강도", "スタン強度")),
    ("weight", ("Weight", "Poids", "Peso", "Gewicht", "Peso", "Вес", "Ciężar", "Gewicht", "Peso", "Peso", "配重", "配重", "무게", "重量")),
))

INGREDIENT = _table((
    ("FUEL1", ("Carbon", "Carbone", "Carbonio", "Kohlenstoff", "Carbono", "Углерод", "Węgiel", "Koolstof", "Carbono", "Carbono", "碳", "碳", "탄소", "炭素")),
    ("HOT1", ("Phosphorus", "Phosphore", "Fosforo", "Phosphor", "Fósforo", "Фосфор", "Fosfor", "Fosfor", "Fósforo", "Fósforo", "磷", "磷", "인", "リン")),
    ("COLD1", ("Dioxite", "Dioxite", "Diossite", "Dioxit", "Dioxita", "Диоксит", "Dioksyt", "Dioxiet", "Dioxite", "Dioxita", "二氧化物", "二氧化物", "디옥사이트", "ジオキサイト")),
    ("TOXIC1", ("Ammonia", "Ammoniac", "Ammoniaca", "Ammoniak", "Amoníaco", "Аммиак", "Amoniak", "Ammoniak", "Amoníaco", "Amônia", "氨", "氨", "암모니아", "アンモニア")),
    ("RADIO1", ("Uranium", "Uranium", "Uranio", "Uran", "Uranio", "Уран", "Uran", "Uranium", "Urânio", "Urânio", "铀", "鈾", "우라늄", "ウラン")),
    ("ANTIMATTER", ("Antimatter", "Antimatière", "Antimateria", "Antimaterie", "Antimateria", "Антиматерия", "Antymateria", "Antimaterie", "Antimatéria", "Antimatéria", "反物质", "反物質", "반물질", "反物質")),
    ("GRENFUEL", ("Unstable Plasma", "Plasma instable", "Plasma instabile", "Instabiles Plasma", "Plasma inestable", "Нестабильная плазма", "Niestabilna plazma", "Instabiel plasma", "Plasma instável", "Plasma instável", "不稳定等离子体", "不穩定等離子體", "불안정 플라스마", "不安定プラズマ")),
    ("STORM_CRYST", ("Storm Crystal", "Cristal de tempête", "Cristallo della tempesta", "Sturmkristall", "Cristal de tormenta", "Штормовой кристалл", "Kryształ burzy", "Stormkristal", "Cristal de tempestade", "Cristal de tempestade", "风暴水晶", "風暴水晶", "폭풍 수정", "ストームクリスタル")),
    ("ROCKETSUB", ("Tritium", "Tritium", "Trizio", "Tritium", "Tritio", "Тритий", "Tryt", "Tritium", "Trítio", "Trítio", "氚", "氚", "삼중수소", "トリチウム")),
    ("ROBOT1", ("Pugneum", "Pugneum", "Pugneum", "Pugneum", "Pugneum", "Пугниум", "Pugneum", "Pugneum", "Pugneum", "Pugneum", "帕格尼姆", "帕格尼姆", "퍼그늄", "パグニウム")),
    ("EX_BLUE", ("Activated Indium", "Indium activé", "Indio attivato", "Aktiviertes Indium", "Indio activado", "Активированный индий", "Aktywowane ind", "Geactiveerd indium", "Índio ativado", "Índio ativado", "活化铟", "活化銦", "활성 인듐", "活性インジウム")),
    ("EX_GREEN", ("Activated Emeril", "Émeril activé", "Emeril attivato", "Aktiviertes Emeril", "Emeril activado", "Активированный эмерил", "Aktywowany emeryl", "Geactiveerd emeril", "Emeril ativado", "Emeril ativado", "活化翠绿", "活化翠綠", "활성 에메릴", "活性エメリル")),
    ("EX_RED", ("Activated Cadmium", "Cadmium activé", "Cadmio attivato", "Aktiviertes Cadmium", "Cadmio activado", "Активированный кадмий", "Aktywowany kadm", "Geactiveerd cadmium", "Cádmio ativado", "Cádmio ativado", "活化镉", "活化鎘", "활성 카드뮴", "活性カドミウム")),
    ("EX_YELLOW", ("Activated Copper", "Cuivre activé", "Rame attivato", "Aktiviertes Kupfer", "Cobre activado", "Активированная медь", "Aktywowana miedź", "Geactiveerd koper", "Cobre ativado", "Cobre ativado", "活化铜", "活化銅", "활성 구리", "活性銅")),
    ("ASTEROID2", ("Gold", "Or", "Oro", "Gold", "Oro", "Золото", "Złoto", "Goud", "Ouro", "Ouro", "金", "金", "금", "金")),
    ("ASTEROID1", ("Silver", "Argent", "Argento", "Silber", "Plata", "Серебро", "Srebro", "Zilver", "Prata", "Prata", "银", "銀", "은", "銀")),
    ("CAVE1", ("Cobalt", "Cobalt", "Cobalto", "Kobalt", "Cobalto", "Кобальт", "Kobalt", "Kobalt", "Cobalto", "Cobalto", "钴", "鈷", "코발트", "コバルト")),
    ("CATALYST1", ("Sodium", "Sodium", "Sodio", "Natrium", "Sodio", "Натрий", "Sód", "Natrium", "Sódio", "Sódio", "钠", "鈉", "나트륨", "ナトリウム")),
    ("CREATURE1", ("Mordite", "Mordite", "Mordite", "Mordit", "Mordita", "Мордит", "Mordyt", "Mordiet", "Mordite", "Mordita", "莫代特", "莫代特", "모다이트", "モーダイト")),
    ("GAS1", ("Sulphurine", "Sulphurine", "Sulphurine", "Sulphurin", "Sulfurina", "Сульфурин", "Sulfuryna", "Sulphurine", "Sulfurina", "Sulfurina", "硫磺素", "硫磺素", "설푸린", "サルファリン")),
    ("LAND2", ("Pure Ferrite", "Ferrite pure", "Ferrite pura", "Reines Ferrit", "Ferrita pura", "Чистый феррит", "Czysty ferryt", "Puur ferriet", "Ferrite pura", "Ferrita pura", "纯铁氧体", "純鐵氧體", "순수 페라이트", "純フェライト")),
    ("LAND3", ("Magnetised Ferrite", "Ferrite magnétisée", "Ferrite magnetizzata", "Magnetisiertes Ferrit", "Ferrita magnetizada", "Намагниченный феррит", "Ferryt magnetyczny", "Gemagnetiseerd ferriet", "Ferrite magnetizada", "Ferrita magnetizada", "磁化铁氧体", "磁化鐵氧體", "자화 페라이트", "磁化フェライト")),
    ("FUEL2", ("Condensed Carbon", "Carbone condensé", "Carbonio condensato", "Kondensierter Kohlenstoff", "Carbono condensado", "Сжатый углерод", "Węgiel skondensowany", "Gecondenseerde koolstof", "Carbono condensado", "Carbono condensado", "浓缩碳", "濃縮碳", "응축 탄소", "凝縮炭素")),
    ("MICROCHIP", ("Microprocessor", "Microprocesseur", "Microprocessore", "Mikroprozessor", "Microprocesador", "Микропроцессор", "Mikroprocesor", "Microprocessor", "Microprocessador", "Microprocessador", "微处理器", "微處理器", "마이크로프로세서", "マイクロプロセッサ")),
    ("NH_DRAGON_HORN", ("Dragon Horn", "Corne de dragon", "Corno di drago", "Drachenhorn", "Cuerno de dragón", "Рог дракона", "Róg smoka", "Drakenhoorn", "Chifre de dragão", "Chifre de dragão", "龙角", "龍角", "용뿔", "竜の角")),
    ("NH_DRAGON_BLOOD", ("Dragon Blood", "Sang de dragon", "Sangue di drago", "Drachenblut", "Sangre de dragón", "Кровь дракона", "Krew smoka", "Drakenbloed", "Sangue de dragão", "Sangue de dragão", "龙血", "龍血", "용혈", "竜の血")),
    ("NH_DRAGON_SCALE", ("Dragon Scale", "Écaille de dragon", "Scaglia di drago", "Drachenschuppe", "Escama de dragón", "Чешуя дракона", "Łuska smoka", "Drakenschub", "Escama de dragão", "Escama de dragão", "龙鳞", "龍鱗", "용비늘", "竜の鱗")),
))

UI = _table((
    ("NH_WDEALER_TITLE", ("Weapon dealer", "Marchand d'armes", "Mercante d'armi", "Waffenhändler", "Comerciante de armas", "Торговец оружием", "Handlarz bronią", "Wapenhandelaar", "Comerciante de armas", "Comerciante de armas", "武器商人", "武器商人", "무기 상인", "武器商人")),
    ("NH_WDEALER_TEXT", (
        "I sell beam weapons and I buy them back. I am not on every station. Abandoned stations do not have me.",
        "Je vends des armes à rayon et je les rachète. Je ne suis pas dans chaque station. Les stations abandonnées ne m'ont pas.",
        "Vendo armi a raggio e le ricompro. Non sono in ogni stazione. Le stazioni abbandonate non mi hanno.",
        "Ich verkaufe Strahlwaffen und kaufe sie zurück. Ich stehe nicht in jeder Station. Verlassene Stationen haben mich nicht.",
        "Vendo armas de rayo y las recompro. No estoy en cada estación. Las estaciones abandonadas no me tienen.",
        "Я продаю лучевое оружие и покупаю его обратно. Меня нет на каждой станции. На брошенных станциях меня нет.",
        "Sprzedaję broń promieniową i odkupuję ją. Nie ma mnie na każdej stacji. Na opuszczonych stacjach mnie nie ma.",
        "Ik verkoop straalwapens en koop ze terug. Ik sta niet op elk station. Verlaten stations hebben mij niet.",
        "Vendo armas de raio e compro-as de volta. Não estou em cada estação. As estações abandonadas não me têm.",
        "Vendo armas de raio e compro de volta. Não estou em toda estação. Estações abandonadas não me têm.",
        "我出售射线武器，也回收它们。我不是每个空间站都在。废弃空间站没有我。",
        "我出售射線武器，也回收它們。我不是每個太空站都在。廢棄太空站沒有我。",
        "광선 무기를 팔고 다시 삽니다. 모든 우주정거장에 있지 않습니다. 버려진 정거장에는 없습니다.",
        "ビーム武器を売り、買い戻します。すべての宇宙ステーションにいるわけではありません。放棄されたステーションにはいません。",
    )),
    ("NH_WDEALER_DRACO", (
        "The dragon horn, blood, and scale are in this game, so the ultimate weapons are on the shelf too.",
        "La corne, le sang et les écailles de dragon sont dans cette partie, donc les armes ultimes sont aussi en rayon.",
        "Il corno, il sangue e le scaglie del drago sono in questa partita, quindi le armi finali sono sullo scaffale.",
        "Drachenhorn, Blut und Schuppen sind in diesem Spiel, also liegen die ultimativen Waffen auch im Regal.",
        "El cuerno, la sangre y las escamas del dragón están en esta partida, así que las armas definitivas también están en el estante.",
        "Рог, кровь и чешуя дракона есть в этой игре, поэтому предельное оружие тоже на полке.",
        "Róg, krew i łuski smoka są w tej grze, więc ostateczna broń też leży na półce.",
        "Drakenhoorn, bloed en schubben zitten in dit spel, dus de uiterste wapens liggen ook in het schap.",
        "O chifre, o sangue e as escamas do dragão estão neste jogo, por isso as armas finais também estão na prateleira.",
        "O chifre, o sangue e as escamas do dragão estão neste jogo, então as armas finais também estão na prateleira.",
        "这局游戏里有龙角、龙血和龙鳞，所以究极武器也在货架上。",
        "這局遊戲裡有龍角、龍血和龍鱗，所以究極武器也在貨架上。",
        "이 게임에는 용뿔, 용혈, 용비늘이 있으므로 궁극 무기도 진열되어 있습니다.",
        "このゲームには竜の角、血、鱗があるので、究極の武器も棚にあります。",
    )),
    ("NH_WBUY_TITLE", ("Buy", "Acheter", "Compra", "Kaufen", "Comprar", "Купить", "Kup", "Kopen", "Comprar", "Comprar", "购买", "購買", "구매", "買う")),
    ("NH_WBUY_TEXT", (
        "Pick a weapon. I take the price in units.",
        "Choisis une arme. Je prends le prix en unités.",
        "Scegli un'arma. Prendo il prezzo in unità.",
        "Wähle eine Waffe. Ich nehme den Preis in Einheiten.",
        "Elige un arma. Cobro el precio en unidades.",
        "Выбери оружие. Я беру цену в юнитах.",
        "Wybierz broń. Biorę cenę w jednostkach.",
        "Kies een wapen. Ik reken de prijs in eenheden.",
        "Escolhe uma arma. Fico com o preço em unidades.",
        "Escolha uma arma. Eu fico com o preço em unidades.",
        "选一把武器。我按单位收取价格。",
        "選一把武器。我按單位收取價格。",
        "무기를 고르세요. 단위로 값을 받습니다.",
        "武器を選んでください。代金はユニットです。",
    )),
    ("NH_WSELL_TITLE", ("Sell", "Vendre", "Vendi", "Verkaufen", "Vender", "Продать", "Sprzedaj", "Verkopen", "Vender", "Vender", "出售", "出售", "판매", "売る")),
    ("NH_WSELL_TEXT", (
        "Pick a weapon from your pack. I pay less than the shelf price.",
        "Choisis une arme dans ton sac. Je paie moins que le prix affiché.",
        "Scegli un'arma dallo zaino. Pago meno del prezzo di banco.",
        "Wähle eine Waffe aus deinem Pack. Ich zahle weniger als den Regalpreis.",
        "Elige un arma de tu mochila. Pago menos que el precio de estante.",
        "Выбери оружие из рюкзака. Я плачу меньше полочной цены.",
        "Wybierz broń z plecaka. Płacę mniej niż cena z półki.",
        "Kies een wapen uit je tas. Ik betaal minder dan de schapprijs.",
        "Escolhe uma arma da mochila. Pago menos que o preço de prateleira.",
        "Escolha uma arma da mochila. Eu pago menos que o preço de prateleira.",
        "从背包里选一把武器。我付的比标价少。",
        "從背包裡選一把武器。我付的比標價少。",
        "가방에서 무기를 고르세요. 진열 가격보다 적게 냅니다.",
        "荷物から武器を選んでください。棚の値段より少なく払います。",
    )),
    ("NH_WBUY_OPT", ("Buy a weapon", "Acheter une arme", "Compra un'arma", "Eine Waffe kaufen", "Comprar un arma", "Купить оружие", "Kup broń", "Een wapen kopen", "Comprar uma arma", "Comprar uma arma", "购买武器", "購買武器", "무기 구매", "武器を買う")),
    ("NH_WSELL_OPT", ("Sell a weapon", "Vendre une arme", "Vendi un'arma", "Eine Waffe verkaufen", "Vender un arma", "Продать оружие", "Sprzedaj broń", "Een wapen verkopen", "Vender uma arma", "Vender uma arma", "出售武器", "出售武器", "무기 판매", "武器を売る")),
    ("NH_WLEAVE", ("Leave", "Partir", "Vai", "Gehen", "Irse", "Уйти", "Odejdź", "Weggaan", "Sair", "Sair", "离开", "離開", "떠나기", "離れる")),
    ("NH_WBACK", ("Back", "Retour", "Indietro", "Zurück", "Volver", "Назад", "Wstecz", "Terug", "Voltar", "Voltar", "返回", "返回", "뒤로", "戻る")),
    ("NH_WINSTALL", ("Install on the multi-tool", "Installer sur le multi-outil", "Installa sul multistrumento", "Auf das Multitool installieren", "Instalar en la multiherramienta", "Установить на мультитул", "Zainstaluj na multitoolu", "Op de multitool installeren", "Instalar na multiferamenta", "Instalar na multiferamenta", "安装到多功能工具", "安裝到多功能工具", "멀티툴에 설치", "マルチツールに装備")),
    ("NH_WOPEN", ("Open the sealed crate", "Ouvrir la caisse scellée", "Apri la cassa sigillata", "Versiegelte Kiste öffnen", "Abrir la caja sellada", "Открыть запечатанный ящик", "Otwórz zapieczętowaną skrzynię", "Verzegelde kist openen", "Abrir a caixa selada", "Abrir a caixa selada", "打开密封箱", "打開密封箱", "봉인 상자 열기", "封印箱を開ける")),
    ("NH_WUP_OPT", ("Buy an upgrade", "Acheter une amélioration", "Compra un miglioramento", "Eine Verbesserung kaufen", "Comprar una mejora", "Купить улучшение", "Kup ulepszenie", "Een verbetering kopen", "Comprar uma melhoria", "Comprar uma melhoria", "购买升级", "購買升級", "업그레이드 구매", "強化を買う")),
    ("NH_WULT_OPT", ("Buy an ultimate", "Acheter une ultime", "Compra una finale", "Eine ultimative kaufen", "Comprar una definitiva", "Купить предельную", "Kup ostateczną", "Een uiterste kopen", "Comprar uma final", "Comprar uma final", "购买究极", "購買究極", "궁극 구매", "究極を買う")),
    ("NH_WULT_SELL", ("Sell an ultimate", "Vendre une ultime", "Vendi una finale", "Eine ultimative verkaufen", "Vender una definitiva", "Продать предельную", "Sprzedaj ostateczną", "Een uiterste verkopen", "Vender uma final", "Vender uma final", "出售究极", "出售究極", "궁극 판매", "究極を売る")),
    ("NH_WUP_TITLE", ("Upgrades", "Améliorations", "Miglioramenti", "Verbesserungen", "Mejoras", "Улучшения", "Ulepszenia", "Verbeteringen", "Melhorias", "Melhorias", "升级", "升級", "업그레이드", "強化")),
    ("NH_WUP_TEXT", (
        "Each upgrade fits one weapon and takes one technology slot on the multi-tool.",
        "Chaque amélioration va sur une arme et prend un emplacement de technologie sur le multi-outil.",
        "Ogni miglioramento va su un'arma e occupa uno slot tecnologia sul multistrumento.",
        "Jede Verbesserung passt auf eine Waffe und belegt einen Technikplatz am Multitool.",
        "Cada mejora va en un arma y ocupa un espacio de tecnología en la multiherramienta.",
        "Каждое улучшение ставится на одно оружие и занимает ячейку технологии на мультитуле.",
        "Każde ulepszenie pasuje do jednej broni i zajmuje slot technologii w multitoolu.",
        "Elke verbetering past op één wapen en neemt één technologieslot op de multitool.",
        "Cada melhoria cabe numa arma e ocupa um espaço de tecnologia na multiferamenta.",
        "Cada melhoria cabe em uma arma e ocupa um espaço de tecnologia na multiferamenta.",
        "每件升级只配一把武器，并占用多功能工具上的一个科技槽。",
        "每件升級只配一把武器，並占用多功能工具上的一個科技槽。",
        "업그레이드 하나는 무기 하나에 맞고 멀티툴 기술 칸 하나를 씁니다.",
        "強化は武器一つに付き、マルチツールのテクノロジー枠を一つ使います。",
    )),
    ("NH_WULT_TITLE", ("Ultimate weapons", "Armes ultimes", "Armi finali", "Ultimative Waffen", "Armas definitivas", "Предельное оружие", "Ostateczna broń", "Uiterste wapens", "Armas finais", "Armas finais", "究极武器", "究極武器", "궁극 무기", "究極の武器")),
    ("NH_WULT_TEXT", (
        "These are made from dragon horn, blood, and scale. Each weapon uses a different mix.",
        "Elles sont faites de corne, de sang et d'écailles de dragon. Chaque arme a un mélange différent.",
        "Sono fatte di corno, sangue e scaglie di drago. Ogni arma ha una miscela diversa.",
        "Sie bestehen aus Drachenhorn, Blut und Schuppen. Jede Waffe hat eine andere Mischung.",
        "Están hechas de cuerno, sangre y escamas de dragón. Cada arma usa una mezcla distinta.",
        "Они сделаны из рога, крови и чешуи дракона. У каждого оружия своя смесь.",
        "Są z rogu, krwi i łusek smoka. Każda broń ma inną mieszankę.",
        "Ze zijn gemaakt van drakenhoorn, bloed en schubben. Elk wapen heeft een andere mix.",
        "São feitas de chifre, sangue e escamas de dragão. Cada arma usa uma mistura diferente.",
        "São feitas de chifre, sangue e escamas de dragão. Cada arma usa uma mistura diferente.",
        "它们由龙角、龙血和龙鳞制成。每把武器的比例不同。",
        "它們由龍角、龍血和龍鱗製成。每把武器的比例不同。",
        "용뿔, 용혈, 용비늘로 만듭니다. 무기마다 비율이 다릅니다.",
        "竜の角、血、鱗で作ります。武器ごとに比率が違います。",
    )),
    ("NH_WCRATE_NAME", ("Sealed weapon crate", "Caisse d'armes scellée", "Cassa di armi sigillata", "Versiegelte Waffenkiste", "Caja de armas sellada", "Запечатанный ящик оружия", "Zapieczętowana skrzynia broni", "Verzegelde wapenkist", "Caixa de armas selada", "Caixa de armas selada", "密封武器箱", "密封武器箱", "봉인 무기 상자", "封印された武器箱")),
    ("NH_WCRATE_SUB", ("Planet find", "Trouvaille de planète", "Ritrovamento sul pianeta", "Planetenfund", "Hallazgo en el planeta", "Находка на планете", "Znalezisko na planecie", "Planeetvondst", "Achado no planeta", "Achado no planeta", "行星发现", "行星發現", "행성 발견", "惑星の発見")),
    ("NH_WCRATE_DESC", (
        "Open it and you receive one of every upgrade. Then install that upgrade on its weapon. The dealer also sells every upgrade.",
        "Ouvre-la et tu reçois une de chaque amélioration. Installe ensuite cette amélioration sur son arme. Le marchand vend aussi chaque amélioration.",
        "Aprila e ricevi uno di ogni miglioramento. Poi installa quel miglioramento sulla sua arma. Il mercante vende anche ogni miglioramento.",
        "Öffne sie und du bekommst eine von jeder Verbesserung. Danach setzt du die Verbesserung auf ihre Waffe. Der Händler verkauft auch jede Verbesserung.",
        "Ábrela y recibes una de cada mejora. Luego instala esa mejora en su arma. El comerciante también vende cada mejora.",
        "Открой его и получишь по одному каждому улучшению. Потом установи это улучшение на его оружие. Торговец тоже продаёт каждое улучшение.",
        "Otwórz ją, a dostaniesz po jednym każdym ulepszeniu. Potem zainstaluj to ulepszenie na jego broni. Handlarz też sprzedaje każde ulepszenie.",
        "Open hem en je krijgt één van elke verbetering. Zet die verbetering daarna op zijn wapen. De handelaar verkoopt ook elke verbetering.",
        "Abre-a e recebes uma de cada melhoria. Depois instala essa melhoria na sua arma. O comerciante também vende cada melhoria.",
        "Abra-a e você recebe uma de cada melhoria. Depois instale essa melhoria na arma dela. O comerciante também vende cada melhoria.",
        "打开后你会得到每一种升级各一件。然后再把那件升级装到对应武器上。商人也出售每一种升级。",
        "打開後你會得到每一種升級各一件。然後再把那件升級裝到對應武器上。商人也出售每一種升級。",
        "열면 업그레이드를 종류마다 하나씩 받습니다. 그다음 그 업그레이드를 해당 무기에 설치합니다. 상인도 모든 업그레이드를 팝니다.",
        "開けると強化を一種類ずつ受け取ります。その後、その強化を対応する武器に装備します。商人もすべての強化を売ります。",
    )),
    ("NH_WCRATE_SELL", ("Sell the sealed crate", "Vendre la caisse scellée", "Vendi la cassa sigillata", "Versiegelte Kiste verkaufen", "Vender la caja sellada", "Продать запечатанный ящик", "Sprzedaj zapieczętowaną skrzynię", "Verzegelde kist verkopen", "Vender a caixa selada", "Vender a caixa selada", "出售密封箱", "出售密封箱", "봉인 상자 판매", "封印箱を売る")),
    ("NH_WTIER_TITLE", ("Tier", "Palier", "Grado", "Rang", "Rango", "Ранг", "Ranga", "Rang", "Escalão", "Grau", "品级", "品級", "티어", "ティア")),
    ("NH_WTIER_TEXT", (
        "Pick C, B, A, or S. A higher tier hits harder, reaches farther, and costs more.",
        "Choisis C, B, A ou S. Un palier plus haut frappe plus fort, porte plus loin et coûte plus.",
        "Scegli C, B, A o S. Un grado più alto colpisce più forte, arriva più lontano e costa di più.",
        "Wähle C, B, A oder S. Ein höherer Rang trifft härter, reicht weiter und kostet mehr.",
        "Elige C, B, A o S. Un rango más alto pega más fuerte, llega más lejos y cuesta más.",
        "Выбери C, B, A или S. Более высокий ранг бьёт сильнее, бьёт дальше и стоит дороже.",
        "Wybierz C, B, A albo S. Wyższa ranga uderza mocniej, sięga dalej i kosztuje więcej.",
        "Kies C, B, A of S. Een hogere rang slaat harder, reikt verder en kost meer.",
        "Escolhe C, B, A ou S. Um escalão mais alto bate mais forte, chega mais longe e custa mais.",
        "Escolha C, B, A ou S. Um grau mais alto bate mais forte, alcança mais longe e custa mais.",
        "选 C、B、A 或 S。更高的品级打得更狠，打得更远，也更贵。",
        "選 C、B、A 或 S。更高的品級打得更狠，打得更遠，也更貴。",
        "C, B, A, S 중에서 고르세요. 높은 티어는 더 세게, 더 멀리, 더 비쌉니다.",
        "C、B、A、S から選んでください。高いティアはより強く、より遠く、より高くつきます。",
    )),
    ("NH_WC_S", ("Sabers", "Sabres", "Sciabole", "Säbel", "Sables", "Сабли", "Szable", "Sabels", "Sabres", "Sabres", "光刃", "光刃", "광검", "光刃")),
    ("NH_WC_T", ("Boomerangs", "Boomerangs", "Boomerang", "Bumerangs", "Bumeranes", "Бумеранги", "Bumerangi", "Boemerangs", "Bumerangues", "Bumerangues", "回旋镖", "迴旋鏢", "부메랑", "ブーメラン")),
    ("NH_WC_D", ("Discs", "Disques", "Dischi", "Scheiben", "Discos", "Диски", "Dyski", "Schijven", "Discos", "Discos", "圆盘", "圓盤", "원반", "円盤")),
    ("NH_WC_L", ("Lances", "Lances", "Lance", "Lanzen", "Lanzas", "Копья", "Włócznie", "Lansen", "Lanças", "Lanças", "长枪", "長槍", "창", "槍")),
    ("NH_WC_C", ("Casters", "Lanceurs", "Lanciatori", "Werfer", "Lanzadores", "Метатели", "Miotacze", "Werpers", "Lançadores", "Lançadores", "施法器", "施法器", "시전기", "射撃器")),
    ("NH_WC_B", ("Bows", "Arcs", "Archi", "Bögen", "Arcos", "Луки", "Łuki", "Bogen", "Arcos", "Arcos", "弓", "弓", "활", "弓")),
))

DESC = _columns((
    "{name}. Tier {grade}, level {level}, {kind}. Damage {damage}, range {range_m}, element {element}. Fire rate {fire_rate} a second, heat {heat}, spread {accuracy} deg, knockback {knockback}, windup {charge} s, magazine {magazine}, status {status} s, crit {crit}. Charge bar {charge_pool}, refill with {fuel}. Price {price} units. The dealer pays {buyback}. Craft: {recipe}. Swing clip: {clip}.",
    "{name}. Palier {grade}, niveau {level}, {kind}. Dégâts {damage}, portée {range_m}, élément {element}. Cadence {fire_rate} par seconde, chaleur {heat}, dispersion {accuracy} deg, recul {knockback}, armement {charge} s, chargeur {magazine}, effet {status} s, critique {crit}. Barre {charge_pool}, recharge avec {fuel}. Prix {price} unités. Le marchand paie {buyback}. Fabrication: {recipe}. Animation: {clip}.",
    "{name}. Grado {grade}, livello {level}, {kind}. Danni {damage}, gittata {range_m}, elemento {element}. Cadenza {fire_rate} al secondo, calore {heat}, dispersione {accuracy} deg, rinculo {knockback}, carica {charge} s, caricatore {magazine}, effetto {status} s, critico {crit}. Barra {charge_pool}, ricarica con {fuel}. Prezzo {price} unità. Il mercante paga {buyback}. Creazione: {recipe}. Animazione: {clip}.",
    "{name}. Rang {grade}, Stufe {level}, {kind}. Schaden {damage}, Reichweite {range_m}, Element {element}. Feuerrate {fire_rate} pro Sekunde, Hitze {heat}, Streuung {accuracy} deg, Rückstoß {knockback}, Ladung {charge} s, Magazin {magazine}, Status {status} s, Krit {crit}. Leiste {charge_pool}, nachfüllen mit {fuel}. Preis {price} Einheiten. Der Händler zahlt {buyback}. Herstellung: {recipe}. Schwunganimation: {clip}.",
    "{name}. Rango {grade}, nivel {level}, {kind}. Daño {damage}, alcance {range_m}, elemento {element}. Cadencia {fire_rate} por segundo, calor {heat}, dispersión {accuracy} deg, empuje {knockback}, carga {charge} s, cargador {magazine}, efecto {status} s, crítico {crit}. Barra {charge_pool}, recarga con {fuel}. Precio {price} unidades. El comerciante paga {buyback}. Fabricación: {recipe}. Animación: {clip}.",
    "{name}. Ранг {grade}, уровень {level}, {kind}. Урон {damage}, дальность {range_m}, элемент {element}. Темп {fire_rate} в секунду, нагрев {heat}, разброс {accuracy} deg, отброс {knockback}, заряд {charge} s, магазин {magazine}, статус {status} s, крит {crit}. Шкала {charge_pool}, заправка {fuel}. Цена {price} юнитов. Торговец платит {buyback}. Крафт: {recipe}. Анимация: {clip}.",
    "{name}. Ranga {grade}, poziom {level}, {kind}. Obrażenia {damage}, zasięg {range_m}, żywioł {element}. Szybkostrzelność {fire_rate} na sekundę, ciepło {heat}, rozrzut {accuracy} deg, odrzut {knockback}, ładowanie {charge} s, magazynek {magazine}, status {status} s, kryt {crit}. Pasek {charge_pool}, uzupełnij {fuel}. Cena {price} jednostek. Handlarz płaci {buyback}. Wytwarzanie: {recipe}. Animacja: {clip}.",
    "{name}. Rang {grade}, niveau {level}, {kind}. Schade {damage}, bereik {range_m}, element {element}. Vuursnelheid {fire_rate} per seconde, hitte {heat}, spreiding {accuracy} deg, terugslag {knockback}, lading {charge} s, magazijn {magazine}, status {status} s, kritiek {crit}. Balk {charge_pool}, vul bij met {fuel}. Prijs {price} eenheden. De handelaar betaalt {buyback}. Maak: {recipe}. Animatie: {clip}.",
    "{name}. Escalão {grade}, nível {level}, {kind}. Dano {damage}, alcance {range_m}, elemento {element}. Cadência {fire_rate} por segundo, calor {heat}, dispersão {accuracy} deg, recuo {knockback}, carga {charge} s, carregador {magazine}, efeito {status} s, crítico {crit}. Barra {charge_pool}, recarrega com {fuel}. Preço {price} unidades. O comerciante paga {buyback}. Fabrico: {recipe}. Animação: {clip}.",
    "{name}. Grau {grade}, nível {level}, {kind}. Dano {damage}, alcance {range_m}, elemento {element}. Cadência {fire_rate} por segundo, calor {heat}, dispersão {accuracy} deg, recuo {knockback}, carga {charge} s, carregador {magazine}, efeito {status} s, crítico {crit}. Barra {charge_pool}, recarrega com {fuel}. Preço {price} unidades. O comerciante paga {buyback}. Fabricação: {recipe}. Animação: {clip}.",
    "{name}。品级 {grade}，等级 {level}，{kind}。伤害 {damage}，射程 {range_m}，元素 {element}。每秒 {fire_rate} 发，热量 {heat}，散布 {accuracy} 度，击退 {knockback}，蓄力 {charge} 秒，弹匣 {magazine}，状态 {status} 秒，暴击 {crit}。充能 {charge_pool}，用 {fuel} 补充。售价 {price} 单位。商人收购 {buyback}。制作：{recipe}。动画：{clip}。",
    "{name}。品級 {grade}，等級 {level}，{kind}。傷害 {damage}，射程 {range_m}，元素 {element}。每秒 {fire_rate} 發，熱量 {heat}，散布 {accuracy} 度，擊退 {knockback}，蓄力 {charge} 秒，彈匣 {magazine}，狀態 {status} 秒，暴擊 {crit}。充能 {charge_pool}，用 {fuel} 補充。售價 {price} 單位。商人收購 {buyback}。製作：{recipe}。動畫：{clip}。",
    "{name}. 티어 {grade}, 레벨 {level}, {kind}. 피해 {damage}, 사거리 {range_m}, 속성 {element}. 초당 {fire_rate}발, 열 {heat}, 분산 {accuracy} deg, 밀치기 {knockback}, 충전 {charge}초, 탄창 {magazine}, 상태 {status}초, 치명 {crit}. 충전 막대 {charge_pool}, {fuel}로 보충. 가격 {price} 유닛. 상인이 {buyback}에 산다. 제작: {recipe}. 애니메이션: {clip}.",
    "{name}。ティア {grade}、レベル {level}、{kind}。ダメージ {damage}、射程 {range_m}、属性 {element}。秒間 {fire_rate} 発、熱 {heat}、拡散 {accuracy} deg、ノックバック {knockback}、チャージ {charge} 秒、マガジン {magazine}、状態 {status} 秒、クリティカル {crit}。チャージ枠 {charge_pool}、{fuel}で補充。価格 {price} ユニット。商人が {buyback} で買う。作成: {recipe}。アニメ: {clip}。",
))

SUB = _columns((
    "{kind}, tier {grade}, level {level}",
    "{kind}, palier {grade}, niveau {level}",
    "{kind}, grado {grade}, livello {level}",
    "{kind}, Rang {grade}, Stufe {level}",
    "{kind}, rango {grade}, nivel {level}",
    "{kind}, ранг {grade}, уровень {level}",
    "{kind}, ranga {grade}, poziom {level}",
    "{kind}, rang {grade}, niveau {level}",
    "{kind}, escalão {grade}, nível {level}",
    "{kind}, grau {grade}, nível {level}",
    "{kind}，品级 {grade}，等级 {level}",
    "{kind}，品級 {grade}，等級 {level}",
    "{kind}, 티어 {grade}, 레벨 {level}",
    "{kind}、ティア {grade}、レベル {level}",
))

BUY = _columns((
    "Buy {name} for {price} units",
    "Acheter {name} pour {price} unités",
    "Compra {name} per {price} unità",
    "{name} für {price} Einheiten kaufen",
    "Comprar {name} por {price} unidades",
    "Купить {name} за {price} юнитов",
    "Kup {name} za {price} jednostek",
    "Koop {name} voor {price} eenheden",
    "Comprar {name} por {price} unidades",
    "Comprar {name} por {price} unidades",
    "购买{name}，{price} 单位",
    "購買{name}，{price} 單位",
    "{name} 구매, {price} 유닛",
    "{name}を{price}ユニットで買う",
))

SELL = _columns((
    "Sell {name} for {buyback} units",
    "Vendre {name} pour {buyback} unités",
    "Vendi {name} per {buyback} unità",
    "{name} für {buyback} Einheiten verkaufen",
    "Vender {name} por {buyback} unidades",
    "Продать {name} за {buyback} юнитов",
    "Sprzedaj {name} za {buyback} jednostek",
    "Verkoop {name} voor {buyback} eenheden",
    "Vender {name} por {buyback} unidades",
    "Vender {name} por {buyback} unidades",
    "出售{name}，{buyback} 单位",
    "出售{name}，{buyback} 單位",
    "{name} 판매, {buyback} 유닛",
    "{name}を{buyback}ユニットで売る",
))

ULT = _columns((
    "Ultimate {name}",
    "Ultime {name}",
    "Finale {name}",
    "Ultimativ {name}",
    "Definitivo {name}",
    "Предел {name}",
    "Ostateczny {name}",
    "Uiterste {name}",
    "Final {name}",
    "Final {name}",
    "究极{name}",
    "究極{name}",
    "궁극 {name}",
    "究極の{name}",
))

UPG_DESC = _columns((
    "{name}. Fits {parent}. {label}: {bonus}. Price {price}. The dealer pays {buyback}.",
    "{name}. Pour {parent}. {label}: {bonus}. Prix {price}. Le marchand paie {buyback}.",
    "{name}. Per {parent}. {label}: {bonus}. Prezzo {price}. Il mercante paga {buyback}.",
    "{name}. Passt auf {parent}. {label}: {bonus}. Preis {price}. Der Händler zahlt {buyback}.",
    "{name}. Para {parent}. {label}: {bonus}. Precio {price}. El comerciante paga {buyback}.",
    "{name}. Для {parent}. {label}: {bonus}. Цена {price}. Торговец платит {buyback}.",
    "{name}. Do {parent}. {label}: {bonus}. Cena {price}. Handlarz płaci {buyback}.",
    "{name}. Past op {parent}. {label}: {bonus}. Prijs {price}. De handelaar betaalt {buyback}.",
    "{name}. Para {parent}. {label}: {bonus}. Preço {price}. O comerciante paga {buyback}.",
    "{name}. Para {parent}. {label}: {bonus}. Preço {price}. O comerciante paga {buyback}.",
    "{name}。配 {parent}。{label}：{bonus}。售价 {price}。商人收购 {buyback}。",
    "{name}。配 {parent}。{label}：{bonus}。售價 {price}。商人收購 {buyback}。",
    "{name}. {parent}용. {label}: {bonus}. 가격 {price}. 상인이 {buyback}에 산다.",
    "{name}。{parent}用。{label}: {bonus}。価格 {price}。商人が {buyback} で買う。",
))

UPG_SUB = _columns((
    "{label}, {kind}, tier {grade}, level {level}",
    "{label}, {kind}, palier {grade}, niveau {level}",
    "{label}, {kind}, grado {grade}, livello {level}",
    "{label}, {kind}, Rang {grade}, Stufe {level}",
    "{label}, {kind}, rango {grade}, nivel {level}",
    "{label}, {kind}, ранг {grade}, уровень {level}",
    "{label}, {kind}, ranga {grade}, poziom {level}",
    "{label}, {kind}, rang {grade}, niveau {level}",
    "{label}, {kind}, escalão {grade}, nível {level}",
    "{label}, {kind}, grau {grade}, nível {level}",
    "{label}，{kind}，品级 {grade}，等级 {level}",
    "{label}，{kind}，品級 {grade}，等級 {level}",
    "{label}, {kind}, 티어 {grade}, 레벨 {level}",
    "{label}、{kind}、ティア {grade}、レベル {level}",
))

for _mapping in (MARK, KIND, LABEL, INGREDIENT, UI):
    _mapping["LatinAmericanSpanish"] = _mapping["Spanish"]
for _line in (DESC, SUB, BUY, SELL, ULT, UPG_DESC, UPG_SUB):
    _line["LatinAmericanSpanish"] = _line["Spanish"]

_PARENTS = {
    (gear.kind, gear.key): gear
    for gear in ALL_GEAR
    if gear.kind in {"weapon", "ultimate"}
}


def _clean(language: str, loc_id: str, text: str) -> str:
    if not text.strip() or any(mark in text for mark in _BAD):
        raise ValueError(f"{language} {loc_id} is empty or has a quote, &, or <")
    return text


def _name(language: str, gear, cache: dict[tuple[str, str], str]) -> str:
    token = (language, gear.product_id)
    if token in cache:
        return cache[token]
    if gear.kind in {"weapon", "ultimate"}:
        text = f"{MARK[language][MARKS[gear.mark_index]]} {KIND[language][gear.weapon_class]} {gear.grade}"
        if gear.kind == "ultimate":
            text = ULT[language].format(name=text)
    elif gear.kind == "upgrade":
        parent = _PARENTS[(gear.parent_kind, gear.parent_key)]
        text = f"{LABEL[language][gear.label_key]} {_name(language, parent, cache)}"
    else:
        raise ValueError(gear.kind)
    cache[token] = _clean(language, gear.name_id, text)
    return cache[token]


def _rows(language: str) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    names: dict[tuple[str, str], str] = {}
    for loc_id in DEALER_LOC:
        rows.append((loc_id, _clean(language, loc_id, UI[language][loc_id])))
    seen_family: set[tuple[str, str]] = set()
    for gear in ALL_GEAR:
        if gear.kind not in {"weapon", "ultimate"}:
            continue
        token = (gear.kind, gear.family)
        if token in seen_family:
            continue
        seen_family.add(token)
        plain = f"{MARK[language][MARKS[gear.mark_index]]} {KIND[language][gear.weapon_class]}"
        if gear.kind == "ultimate":
            rows.append((f"NH_WFZ_{gear.family}", _clean(language, f"NH_WFZ_{gear.family}", ULT[language].format(name=plain))))
        else:
            rows.append((f"NH_WF_{gear.family}", _clean(language, f"NH_WF_{gear.family}", plain)))
    for gear in ALL_GEAR:
        if gear.kind == "crate":
            continue
        title = _name(language, gear, names)
        kind = KIND[language][gear.weapon_class]
        if gear.kind == "upgrade":
            parent = _PARENTS[(gear.parent_kind, gear.parent_key)]
            fields = {
                "name": title,
                "parent": _name(language, parent, names),
                "label": LABEL[language][gear.label_key],
                "bonus": num(float(gear.stats[0][1])),
                "price": num(gear.price),
                "buyback": num(gear.buyback_units()),
                "kind": kind,
                "grade": gear.grade,
                "level": num(gear.level),
            }
            sub = UPG_SUB[language].format(**fields)
            desc = UPG_DESC[language].format(**fields)
        else:
            fuel_id = ELEMENTS[gear.element_key].fuel_id
            fuel = INGREDIENT[language][fuel_id]
            recipe = ", ".join(f"{item.amount} {INGREDIENT[language][item.item_id]}" for item in gear.recipe)
            fields = {
                "name": title,
                "grade": gear.grade,
                "level": num(gear.level),
                "kind": kind,
                "damage": num(gear.damage),
                "range_m": num(gear.range_m),
                "element": fuel,
                "fire_rate": num(gear.fire_rate),
                "heat": num(gear.heat),
                "accuracy": num(gear.accuracy),
                "knockback": num(gear.knockback),
                "charge": num(gear.charge),
                "magazine": num(gear.magazine),
                "status": num(gear.status),
                "crit": num(gear.crit),
                "charge_pool": num(gear.charge_pool),
                "fuel": fuel,
                "price": num(gear.price),
                "buyback": num(gear.buyback_units()),
                "recipe": recipe,
                "clip": CLASSES[gear.weapon_class].clip,
            }
            sub = SUB[language].format(**fields)
            desc = DESC[language].format(**fields)
        pairs = (
            (gear.name_id, title),
            (gear.lower_id, title.lower()),
            (gear.sub_id, sub),
            (gear.desc_id, desc),
            (gear.buy_option_id, BUY[language].format(**fields) if gear.buy_option_id else ""),
            (gear.sell_option_id, SELL[language].format(**fields) if gear.sell_option_id else ""),
        )
        for loc_id, text in pairs:
            if not loc_id or loc_id in DEALER_LOC:
                continue
            rows.append((loc_id, _clean(language, loc_id, text)))
    return rows


def _build_extra() -> dict[str, dict[str, str]]:
    missing_ui = [key for key in DEALER_LOC if key not in UI["English"]]
    if missing_ui:
        raise ValueError(f"dealer lines missing {missing_ui}")
    for language, frame in DESC.items():
        for key in _WEAPON_KEYS:
            if "{" + key + "}" not in frame:
                raise ValueError(f"{language} description dropped {key}")
    for language, frame in UPG_DESC.items():
        for key in _UPGRADE_KEYS:
            if "{" + key + "}" not in frame:
                raise ValueError(f"{language} upgrade description dropped {key}")
    if DESC["SimplifiedChinese"] == DESC["TraditionalChinese"]:
        raise ValueError("simplified and traditional weapon lines match")
    if INGREDIENT["SimplifiedChinese"]["ANTIMATTER"] == INGREDIENT["TraditionalChinese"]["ANTIMATTER"]:
        raise ValueError("antimatter needs two Chinese scripts")
    extra: dict[str, dict[str, str]] = {}
    for language in COLUMN_ORDER:
        if language in {"English", "USEnglish", "TencentChinese"}:
            continue
        extra[language] = {loc_id: text for loc_id, text in _rows(language)}
    _rows("English")
    return extra


EXTRA = _build_extra()


def english_rows() -> list[tuple[str, str]]:
    return _rows("English")


def build_loctable_mxml() -> str:
    from null_horizon.lang import localised

    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<Data template="cTkLocalisationTable">',
        "\t<Property name=\"Table\">",
    ]
    for loc_id, english in english_rows():
        columns = localised(loc_id, english)
        lines.append(f'\t\t<Property name="Table" value="TkLocalisationEntry" _id="{loc_id}">')
        lines.append(f'\t\t\t<Property name="Id" value="{loc_id}" />')
        for language in COLUMN_ORDER:
            value = escape(columns[language], {'"': "&quot;"})
            lines.append(f'\t\t\t<Property name="{language}" value="{value}" />')
        lines.append("\t\t</Property>")
    lines.extend(["\t</Property>", "</Data>", ""])
    return "\n".join(lines)


def merge_loctable(existing: str, addition: str) -> str:
    from null_horizon.weapons import _exact_spans

    def ident(block: str) -> str:
        match = re.search(r'<Property name="Id" value="([^"]*)"', block)
        if match is None:
            raise ValueError("loc entry has no id")
        return match.group(1)

    have = {ident(block) for _start, _end, block in _exact_spans(existing, "TkLocalisationEntry")}
    extra = [
        block
        for _start, _end, block in _exact_spans(addition, "TkLocalisationEntry")
        if ident(block) not in have
    ]
    if not extra:
        return existing
    close = existing.rfind("</Data>")
    prop = existing.rfind("</Property>", 0, close)
    if close < 0 or prop < 0:
        raise ValueError("loc table has no list to extend")
    return existing[:prop] + "\n".join(extra) + "\n" + existing[prop:]
